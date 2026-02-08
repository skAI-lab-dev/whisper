from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.cors import CORSMiddleware
import openai
import tempfile
import os

from bpmn_assistant.api.requests import (
    AvailableProvidersRequest,
    BpmnToJsonRequest,
    ConversationalRequest,
    DetermineIntentRequest,
    ModifyBpmnRequest,
)
from bpmn_assistant.core import handle_exceptions
from bpmn_assistant.core.enums import OutputMode
from bpmn_assistant.services import (
    BpmnJsonGenerator,
    BpmnModelingService,
    BpmnXmlGenerator,
    ConversationalService,
    determine_intent,
)
from bpmn_assistant.utils import (
    extract_images_from_message_history,
    get_available_providers,
    get_llm_facade,
    replace_reasoning_model,
)

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "https://bpmn-frontend.onrender.com",
]


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom error handler for validation errors
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Translate common validation errors to Russian
    error_messages = []
    for error in exc.errors():
        field = ".".join(str(x) for x in error["loc"][1:]) if len(error["loc"]) > 1 else str(error["loc"][0])
        msg = error["msg"]
        
        # Translate common error messages
        if "Input should be a valid list" in msg:
            translated_msg = f"Поле '{field}' должно быть списком"
        elif "Input should be a valid string" in msg:
            translated_msg = f"Поле '{field}' должно быть строкой"
        elif "Input should be a valid boolean" in msg:
            translated_msg = f"Поле '{field}' должно быть логическим значением"
        elif "Field required" in msg:
            translated_msg = f"Поле '{field}' обязательно для заполнения"
        elif "Input should be a valid integer" in msg:
            translated_msg = f"Поле '{field}' должно быть числом"
        else:
            translated_msg = f"Ошибка валидации поля '{field}': {msg}"
        
        error_messages.append(translated_msg)
    
    return JSONResponse(
        status_code=422,
        content={"detail": error_messages}
    )

bpmn_modeling_service = BpmnModelingService()
bpmn_xml_generator = BpmnXmlGenerator()


@app.get("/")
async def health_check():
    """Health check endpoint for Render"""
    return {
        "status": "ok",
        "service": "bpmn-assistant",
        "version": "1.0.0"
    }


@app.head("/health")
def health_head():
    return Response(status_code=200)


@app.post("/bpmn_to_json")
@handle_exceptions
async def _bpmn_to_json(request: BpmnToJsonRequest) -> JSONResponse:
    """
    Convert the BPMN XML to its JSON representation
    """
    bpmn_json_generator = BpmnJsonGenerator()
    result = bpmn_json_generator.create_bpmn_json(request.bpmn_xml)
    return JSONResponse(content=result)


@app.post("/available_providers")
@handle_exceptions
async def _available_providers(request: AvailableProvidersRequest) -> JSONResponse:
    """
    Get the available LLM providers
    """
    providers = get_available_providers(api_keys=request.api_keys)
    return JSONResponse(content=providers)


@app.post("/determine_intent")
@handle_exceptions
async def _determine_intent(request: DetermineIntentRequest) -> JSONResponse:
    """
    Determine the intent of the user query
    """
    model = replace_reasoning_model(request.model)
    llm_facade = get_llm_facade(model, api_keys=request.api_keys)
    images = extract_images_from_message_history(request.message_history)
    intent = determine_intent(llm_facade, request.message_history, images=images)
    return JSONResponse(content=intent)


@app.post("/analyze")
@handle_exceptions
async def _analyze(request: DetermineIntentRequest) -> JSONResponse:
    """
    Analyze a process description and ask clarifying questions if needed.
    """
    llm_facade = get_llm_facade(request.model, api_keys=request.api_keys)
    images = extract_images_from_message_history(request.message_history)
    
    analysis_result = bpmn_modeling_service.analyze_process(
        llm_facade,
        request.message_history,
        images=images,
    )
    
    return JSONResponse(content={
        "ready_to_create": analysis_result.get("ready_to_create", False),
        "analysis": analysis_result
    })


@app.post("/modify")
@handle_exceptions
async def _modify(request: ModifyBpmnRequest) -> JSONResponse:
    """
    Modify the BPMN process based on the user query. If the request does not contain a BPMN JSON,
    then create a new BPMN process. Otherwise, edit the existing BPMN process.
    """
    llm_facade = get_llm_facade(request.model, api_keys=request.api_keys)
    text_llm_facade = get_llm_facade(
        request.model, OutputMode.TEXT, api_keys=request.api_keys
    )
    images = extract_images_from_message_history(request.message_history)

    if request.process:
        process = bpmn_modeling_service.edit_bpmn(
            llm_facade,
            text_llm_facade,
            request.process,
            request.message_history,
            images=images,
        )
    else:
        # Check if we should analyze first or create directly
        if bpmn_modeling_service.should_create_diagram(llm_facade, request.message_history, images):
            process = bpmn_modeling_service.create_bpmn(
                llm_facade,
                request.message_history,
                images=images,
            )
        else:
            # Return analysis instead of creating diagram
            analysis = bpmn_modeling_service.analyze_process(
                llm_facade,
                request.message_history,
                images=images,
            )
            return JSONResponse(content={"analysis": analysis, "needs_analysis": True})

    bpmn_xml_string = bpmn_xml_generator.create_bpmn_xml(process)
    return JSONResponse(content={"bpmn_xml": bpmn_xml_string, "bpmn_json": process})


@app.post("/talk")
async def _talk(request: ConversationalRequest) -> StreamingResponse:
    model = replace_reasoning_model(request.model)
    conversational_service = ConversationalService(model, api_keys=request.api_keys)
    images = extract_images_from_message_history(request.message_history)

    if request.needs_to_be_final_comment:
        response_generator = conversational_service.make_final_comment(
            request.message_history, request.process, images=images
        )
    else:
        response_generator = conversational_service.respond_to_query(
            request.message_history, request.process, images=images
        )

    return StreamingResponse(response_generator)


@app.post("/transcribe_audio")
@handle_exceptions
async def _transcribe_audio(audio_file: UploadFile = File(...)) -> JSONResponse:
    """
    Transcribe audio file using OpenAI Whisper
    """
    try:
        # Create a temporary file to store the uploaded audio
        with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as temp_file:
            content = await audio_file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        # Initialize OpenAI client
        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Transcribe the audio file
        with open(temp_file_path, "rb") as audio_file_obj:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file_obj,
                language="ru"  # Set to Russian for better transcription
            )
        
        # Clean up the temporary file
        os.unlink(temp_file_path)
        
        return JSONResponse(content={"transcript": transcript.text})
        
    except Exception as e:
        # Clean up the temporary file if it exists
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        raise e
