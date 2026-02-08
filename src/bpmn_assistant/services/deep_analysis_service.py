import json
import traceback
from typing import Dict, Any

from bpmn_assistant.config import logger
from bpmn_assistant.core import LLMFacade, MessageItem, MessageImage
from bpmn_assistant.prompts import PromptTemplateProcessor
from bpmn_assistant.utils import message_history_to_string


class DeepAnalysisService:
    """
    Service for performing deep analysis of business processes before BPMN creation.
    """

    def __init__(self):
        self.prompt_processor = PromptTemplateProcessor()

    def analyze_process_intent(
        self,
        llm_facade: LLMFacade,
        message_history: list[MessageItem],
        images: list[MessageImage] | None = None,
    ) -> Dict[str, Any]:
        """
        Analyze the user's intent to determine if deep analysis is needed.
        
        Args:
            llm_facade: The LLMFacade object.
            message_history: The message history.
            images: Optional list of images to attach to the request.
            
        Returns:
            Dict containing intent analysis results.
        """
        prompt = self.prompt_processor.render_template(
            "determine_analysis_intent.jinja2",
            message_history=message_history_to_string(message_history),
        )

        try:
            response = llm_facade.call(prompt, max_tokens=1000, images=images)
            logger.debug(f"Analysis intent response: {json.dumps(response, indent=2)}")
            return response
        except Exception as e:
            logger.error(f"Error analyzing process intent: {str(e)}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            # Default to analysis if there's an error
            return {
                "intent": "analyze",
                "reasoning": "Error occurred during analysis, defaulting to deep analysis",
                "missing_details": ["Unable to determine specific missing details due to error"]
            }

    def perform_deep_analysis(
        self,
        llm_facade: LLMFacade,
        message_history: list[MessageItem],
        images: list[MessageImage] | None = None,
    ) -> str:
        """
        Perform deep analysis of the process and ask clarifying questions.
        
        Args:
            llm_facade: The LLMFacade object.
            message_history: The message history.
            images: Optional list of images to attach to the request.
            
        Returns:
            String containing the analysis and questions for the user.
        """
        prompt = self.prompt_processor.render_template(
            "analyze_process_deeply.jinja2",
            message_history=message_history_to_string(message_history),
        )

        try:
            response = llm_facade.call(prompt, max_tokens=2000, images=images)
            logger.debug(f"Deep analysis response: {response}")
            
            # Parse JSON response
            if isinstance(response, str):
                try:
                    response_data = json.loads(response)
                    return response_data
                except json.JSONDecodeError:
                    # If not JSON, return as text with ready_to_create: false
                    return {
                        "ready_to_create": False,
                        "response": response
                    }
            elif isinstance(response, dict):
                return response
            else:
                return {
                    "ready_to_create": False,
                    "response": str(response)
                }
        except Exception as e:
            logger.error(f"Error performing deep analysis: {str(e)}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {
                "ready_to_create": False,
                "response": (
                    "Я понимаю, что вы хотите создать процесс, но мне нужно больше деталей. "
                    "Пожалуйста, уточните: кто участвует в процессе, какие шаги выполняются, "
                    "есть ли временные ограничения, и что происходит в случае ошибок или исключений."
                )
            }

    def should_create_diagram(
        self,
        llm_facade: LLMFacade,
        message_history: list[MessageItem],
        images: list[MessageImage] | None = None,
    ) -> bool:
        """
        Determine if there's enough information to create a BPMN diagram.
        
        Args:
            llm_facade: The LLMFacade object.
            message_history: The message history.
            images: Optional list of images to attach to the request.
            
        Returns:
            Boolean indicating whether to create the diagram.
        """
        analysis = self.analyze_process_intent(llm_facade, message_history, images)
        return analysis.get("intent") == "create"
