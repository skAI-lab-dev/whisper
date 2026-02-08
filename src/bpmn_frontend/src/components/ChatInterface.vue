<template>
  <div class="chat-interface">
    <div class="sticky-top">
      <div class="d-flex align-center justify-space-between pa-2 gap-4">
        <div class="d-flex align-center">
          <!-- Logo removed to avoid duplication with ProcessWorkspace -->
        </div>
        <div class="d-flex align-center">
          <v-tooltip text="New chat" location="bottom">
            <template v-slot:activator="{ props }">
              <v-btn
                v-bind="props"
                @click="reset"
                :disabled="isLoading || messages.length === 0"
                icon="mdi-refresh"
                variant="text"
                size="medium"
                color="blue"
                class="mr-5"
              >
              </v-btn>
            </template>
          </v-tooltip>

          <v-tooltip
            text="Download BPMN"
            v-if="isDownloadReady"
            location="bottom"
          >
            <template v-slot:activator="{ props }">
              <v-btn
                v-bind="props"
                @click="onDownload"
                :disabled="isLoading"
                icon="mdi-download"
                variant="text"
                size="medium"
                color="orange"
                class="mr-5"
              >
              </v-btn>
            </template>
          </v-tooltip>
          <v-tooltip text="API Keys" location="bottom" v-if="isHostedVersion">
            <template v-slot:activator="{ props }">
              <v-btn
                v-bind="props"
                @click="showApiKeysModal = true"
                icon="mdi-key"
                variant="text"
                size="medium"
                color="grey-darken-1"
                class="mr-2"
              >
              </v-btn>
            </template>
          </v-tooltip>
          <!-- Model is hardcoded to GPT-5 -->
        </div>
      </div>
    </div>

    <ApiKeysModal
      v-if="isHostedVersion"
      :show="showApiKeysModal"
      :can-cancel="hasAvailableProviders"
      @close="showApiKeysModal = false"
      @keys-updated="handleKeysUpdated"
    />

    <div class="message-container">
      <div v-if="messages.length > 0" class="message-list">
        <MessageCard
          v-for="(message, index) in messages"
          :key="index"
          :role="message.role"
          :content="message.content"
          :images="message.images || []"
        />

        <LoadingIndicator v-if="isLoading" />
      </div>

      <div v-if="messages.length === 0">
        <MessageCard
          role="assistant"
          content="Добро пожаловать в BPMN Assistant! Я могу помочь вам понять и создать BPMN процессы. Давайте начнем с обсуждения ваших потребностей в BPMN или создания нового процесса с нуля. Как бы вы хотели начать?"
        />
      </div>

      <v-alert
        v-if="hasError"
        type="error"
        :text="errorMessage || defaultErrorMessage"
        class="mb-5 text-body-2"
        closable
        @click:close="clearError"
      />
    </div>

    <div
      class="input-area"
      :class="{ 'drag-over': isDragging }"
      @dragover="handleDragOver"
      @dragenter="handleDragEnter"
      @dragleave="handleDragLeave"
      @drop="handleDrop"
    >
      <div class="input-wrapper">
        <!-- Image previews -->
        <div v-if="selectedImages.length > 0" class="image-preview-container">
          <div
            v-for="(image, index) in selectedImages"
            :key="index"
            class="image-preview-item"
          >
            <img :src="image.preview" :alt="image.name" class="preview-image" />
            <v-btn
              @click="removeImage(index)"
              icon="mdi-close"
              size="x-small"
              class="remove-image-btn"
              color="error"
              variant="text"
            >
            </v-btn>
          </div>
        </div>
        <div class="input-controls">
          <input
            type="file"
            ref="fileInput"
            @change="handleFileSelect"
            accept="image/*"
            multiple
            style="display: none"
          />
          
          <div class="input-container">
            <div class="input-actions">
              <v-tooltip
                text="Загрузить изображение"
                location="top"
              >
                <template v-slot:activator="{ props }">
                  <v-btn
                    v-bind="props"
                    @click="triggerFileInput"
                    :disabled="isLoading"
                    icon="mdi-plus"
                    variant="text"
                    size="small"
                    class="action-button"
                    color="grey-darken-1"
                  >
                  </v-btn>
                </template>
              </v-tooltip>
              
              <VoiceInput
                :disabled="isLoading"
                @transcript="handleVoiceTranscript"
                @error="handleVoiceError"
              />
            </div>
            
            <v-textarea
              placeholder="Начните описывать ваш процесс"
              v-model="currentInput"
              :disabled="isLoading"
              :counter="10000"
              rows="3"
              auto-grow
              @keydown.enter.prevent="handleKeyDown"
              @paste="handlePaste"
              hide-details
              class="input-textarea"
              density="comfortable"
              variant="outlined"
              bg-color="white"
              flat
            >
            </v-textarea>
            
            <v-btn
              @click="handleMessageSubmit"
              :disabled="isLoading || (!currentInput.trim() && selectedImages.length === 0)"
              color="primary"
              class="send-button"
              icon="mdi-send"
              variant="text"
              size="small"
            >
            </v-btn>
          </div>
        </div>
      </div>
    </div>


    <v-snackbar
      v-model="showImageLimitSnackbar"
      :timeout="3000"
      color="warning"
      location="top"
    >
      Only 3 images per message are allowed
      <template v-slot:actions>
        <v-btn
          color="white"
          variant="text"
          @click="showImageLimitSnackbar = false"
        >
          Close
        </v-btn>
      </template>
    </v-snackbar>
  </div>
</template>

<script>
// ModelPicker removed - using hardcoded GPT-5
import MessageCard from './MessageCard.vue';
import LoadingIndicator from './LoadingIndicator.vue';
import ApiKeysModal from './ApiKeysModal.vue';
import VoiceInput from './VoiceInput.vue';
import { toRaw } from 'vue';
import Intent from '../enums/Intent';
import { bpmnAssistantUrl, isHostedVersion } from '../config';
import { getApiKeys } from '../utils/apiKeys';

export default {
  name: 'ChatInterface',
  components: {
    MessageCard,
    LoadingIndicator,
    ApiKeysModal,
    VoiceInput,
  },
  props: {
    onBpmnXmlReceived: Function,
    onBpmnJsonReceived: Function,
    onDownload: Function,
    isDownloadReady: Boolean,
    process: Object,
  },
  data() {
    return {
      isLoading: false,
      messages: [],
      currentInput: '',
      selectedModel: 'gpt-5', // Hardcoded to GPT-5
      hasError: false,
      errorMessage: '',
      defaultErrorMessage: 'An error occurred while processing your request. Please try again.',
      selectedImages: [],
      isDragging: false,
      showImageLimitSnackbar: false,
      conversationHasImages: false,
      showApiKeysModal: false,
      hasAvailableProviders: false,
      isHostedVersion: isHostedVersion,
    };
  },
  mounted() {
    this.loadProcessState();
  },
  computed: {
    isOpenAIModel() {
      return (
        this.selectedModel === 'gpt-5' ||
        this.selectedModel === 'gpt-5-mini' ||
        this.selectedModel === 'gpt-4.1'
      );
    },
    hasImages() {
      return this.selectedImages.length > 0 || this.conversationHasImages;
    },
  },
  methods: {
    reset() {
      this.messages = [];
      this.currentInput = '';
      this.clearError();
      this.selectedImages = [];
      this.conversationHasImages = false;
      this.onBpmnJsonReceived(null);
      this.onBpmnXmlReceived('');
    },
    // setSelectedModel removed - using hardcoded GPT-5
    handleKeyDown(event) {
      if (event.shiftKey && event.key === 'Enter') {
        // Manually insert a newline character
        event.preventDefault();
        const cursorPosition = event.target.selectionStart;
        const textBeforeCursor = this.currentInput.slice(0, cursorPosition);
        const textAfterCursor = this.currentInput.slice(cursorPosition);
        this.currentInput = textBeforeCursor + '\n' + textAfterCursor;

        // Move the cursor to the correct position after inserting the newline
        this.$nextTick(() => {
          event.target.selectionStart = event.target.selectionEnd =
            cursorPosition + 1;
        });
      } else if (event.key === 'Enter') {
        // Submit message when only Enter is pressed
        event.preventDefault();
        this.handleMessageSubmit();
      }
    },
    async handleMessageSubmit() {
      if (!this.currentInput.trim()) {
        return;
      }

      if (!this.selectedModel) {
        alert('You need to select a model first.');
        return;
      }

      if (this.currentInput.length > 20000) {
        alert('Message is too long. Please keep it under 20,000 characters.');
        return;
      }

      // Clear any previous errors
      this.clearError();

      // Create the message object with text and images
      const message = {
        content: this.currentInput,
        role: 'user',
        images: this.selectedImages.map((img) => ({
          preview: img.preview,
          name: img.name,
        })),
      };

      // Track if conversation has images
      if (this.selectedImages.length > 0) {
        this.conversationHasImages = true;
      }

      this.messages.push(message);
      this.currentInput = '';
      this.selectedImages = []; // Clear selected images after sending
      
      // Save process state
      this.saveProcessState();

      this.$nextTick(() => {
        this.scrollToBottom();
      });

      const intent = await this.determineIntent();

      switch (intent) {
        case Intent.TALK:
          await this.talk(this.process, this.selectedModel, false);
          this.$nextTick(() => {
            this.scrollToBottom();
          });
          break;
        case Intent.MODIFY:
          this.isLoading = true;
          this.$nextTick(() => {
            this.scrollToBottom();
          });
          const result = await this.modify(
            this.process,
            this.selectedModel
          );
          
          // Check if BPMN was actually created (not just analysis)
          if (result && result.bpmnJson && result.bpmnXml) {
            this.onBpmnJsonReceived(result.bpmnJson);
            this.onBpmnXmlReceived(result.bpmnXml);
            this.isLoading = false;
            await this.talk(result.bpmnJson, this.selectedModel, true); // Make final comment
            this.$nextTick(() => {
              this.scrollToBottom();
            });
          }
          // If result is null, it means we got analysis and it was already handled
          break;
        case Intent.ANALYZE:
          await this.analyze(this.selectedModel);
          this.$nextTick(() => {
            this.scrollToBottom();
          });
          break;
        default:
          console.error('Unknown intent:', intent);
          if (!this.hasError) {
            this.setError();
          }
      }
    },
    async determineIntent() {
      const apiKeys = getApiKeys();
      const payload = {
        message_history: toRaw(this.messages),
        model: this.selectedModel,
        api_keys: apiKeys,
      };

      try {
        const response = await fetch(`${bpmnAssistantUrl}/determine_intent`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          console.error(`HTTP error! Status: ${response.status}`);
          await this.handleErrorResponse(response, 'Failed to determine intent.');
          return;
        }

        const data = await response.json();

        if (!Object.values(Intent).includes(data.intent)) {
          console.error('Unknown intent:', data.intent);
          if (!this.hasError) {
            this.setError();
          }
          return;
        }

        return data.intent;
      } catch (error) {
        console.error('Error determining intent:', error);
        this.setError(error?.message);
      }
    },
    async talk(process, selectedModel, needsToBeFinalComment) {
      try {
        const apiKeys = getApiKeys();
        const payload = {
          message_history: toRaw(this.messages),
          process: process,
          model: selectedModel,
          needs_to_be_final_comment: needsToBeFinalComment,
          api_keys: apiKeys,
        };

        const response = await fetch(`${bpmnAssistantUrl}/talk`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          console.error(`HTTP error! Status: ${response.status}`);
          await this.handleErrorResponse(
            response,
            'Unable to process the assistant response.'
          );
          return;
        }

        // Handle the response as a stream
        const reader = response.body.getReader();

        const updateOrAddLastMessage = (newText) => {
          if (
            this.messages.length > 0 &&
            this.messages[this.messages.length - 1].role === 'assistant'
          ) {
            const lastMessage = this.messages[this.messages.length - 1];
            lastMessage.content = (lastMessage.content || '') + newText;
          } else {
            this.messages.push({ content: newText, role: 'assistant' });
          }
        };

        const processText = async ({ done, value }) => {
          if (done) {
            console.log('Stream complete');
            return;
          }

          const chunk = new TextDecoder('utf-8').decode(value);
          // console.log(JSON.stringify(chunk));
          updateOrAddLastMessage(chunk);

          return reader.read().then(processText);
        };

        return reader.read().then(processText);
      } catch (error) {
        console.error('Error responding to user query:', error);
        this.setError(error?.message);
      }
    },
    async modify(process, selectedModel) {
      try {
        const apiKeys = getApiKeys();
        
        // Parse process if it's a string (JSON)
        let parsedProcess = null;
        if (process) {
          if (typeof process === 'string') {
            try {
              parsedProcess = JSON.parse(process);
            } catch (e) {
              console.error('Error parsing process JSON:', e);
              parsedProcess = null;
            }
          } else {
            parsedProcess = process;
          }
        }
        
        const payload = {
          message_history: toRaw(this.messages),
          process: parsedProcess,
          model: selectedModel,
          api_keys: apiKeys,
        };

        const response = await fetch(`${bpmnAssistantUrl}/modify`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          console.error(`HTTP error! Status: ${response.status}`);
          this.isLoading = false;
          await this.handleErrorResponse(response, 'Unable to modify the BPMN process.');
          return;
        }

        const data = await response.json();

        // Check if we received analysis instead of BPMN data
        if (data.needs_analysis) {
          // Add the analysis as an assistant message
          this.messages.push({ 
            content: data.analysis, 
            role: 'assistant' 
          });
          this.isLoading = false;
          this.$nextTick(() => {
            this.scrollToBottom();
          });
          return null; // Return null to indicate no BPMN was created
        }

        console.log('BPMN JSON received:', data.bpmn_json);

        return {
          bpmnXml: data.bpmn_xml,
          bpmnJson: data.bpmn_json,
        };
      } catch (error) {
        console.error('Error modifying BPMN:', error);
        this.isLoading = false;
        this.setError(error?.message);
      }
    },
    async analyze(selectedModel) {
      try {
        const apiKeys = getApiKeys();
        const payload = {
          message_history: toRaw(this.messages),
          model: selectedModel,
          api_keys: apiKeys,
        };

        const response = await fetch(`${bpmnAssistantUrl}/analyze`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          console.error(`HTTP error! Status: ${response.status}`);
          await this.handleErrorResponse(response, 'Unable to analyze the process.');
          return;
        }

        const data = await response.json();
        
        // Check if we have enough information to create BPMN
        if (data.ready_to_create) {
          // We have enough information, create the BPMN diagram
          this.isLoading = true;
          this.$nextTick(() => {
            this.scrollToBottom();
          });
          
          const result = await this.modify(null, selectedModel);
          
          if (result && result.bpmnJson && result.bpmnXml) {
            this.onBpmnJsonReceived(result.bpmnJson);
            this.onBpmnXmlReceived(result.bpmnXml);
            this.isLoading = false;
            await this.talk(result.bpmnJson, selectedModel, true); // Make final comment
            this.$nextTick(() => {
              this.scrollToBottom();
            });
          }
        } else {
          // Not enough information yet, continue asking questions
        this.messages.push({ 
          content: data.analysis.response, 
          role: 'assistant' 
        });
        
        // Save process state
        this.saveProcessState();
        }
        
      } catch (error) {
        console.error('Error analyzing process:', error);
        this.setError(error?.message);
      }
    },
    scrollToBottom() {
      const messageContainer = this.$el.querySelector('.message-container');
      messageContainer.scrollTop = messageContainer.scrollHeight;
    },
    handleFileSelect(event) {
      const files = Array.from(event.target.files);
      this.processFiles(files);
    },
    processFiles(files) {
      const imageFiles = files.filter((file) =>
        file.type.startsWith('image/')
      );

      // Limit to max 3 images
      const remainingSlots = 3 - this.selectedImages.length;

      if (imageFiles.length > remainingSlots) {
        this.showImageLimitSnackbar = true;
      }

      const filesToAdd = imageFiles.slice(0, remainingSlots);

      filesToAdd.forEach((file) => {
        const reader = new FileReader();
        reader.onload = (e) => {
          this.selectedImages.push({
            file: file,
            preview: e.target.result,
            name: file.name,
          });
        };
        reader.readAsDataURL(file);
      });
    },
    removeImage(index) {
      this.selectedImages.splice(index, 1);
    },
    triggerFileInput() {
      this.$refs.fileInput.click();
    },
    handleDragOver(event) {
      event.preventDefault();
      this.isDragging = true;
    },
    handleDragEnter(event) {
      event.preventDefault();
      this.isDragging = true;
    },
    handleDragLeave(event) {
      event.preventDefault();
      // Only set isDragging to false if we're leaving the input-area entirely
      if (event.target.classList.contains('input-area')) {
        this.isDragging = false;
      }
    },
    handleDrop(event) {
      event.preventDefault();
      this.isDragging = false;

      if (!this.isOpenAIModel) {
        return;
      }

      const files = Array.from(event.dataTransfer.files);
      this.processFiles(files);
    },
    handlePaste(event) {
      if (!this.isOpenAIModel) {
        return;
      }

      const items = event.clipboardData?.items;
      if (!items) return;

      const imageItems = Array.from(items).filter((item) =>
        item.type.startsWith('image/')
      );

      if (imageItems.length > 0) {
        event.preventDefault(); // Prevent default paste behavior for images

        const files = imageItems.map((item) => item.getAsFile()).filter(Boolean);
        this.processFiles(files);
      }
    },
    clearError() {
      this.hasError = false;
      this.errorMessage = '';
    },
    setError(message) {
      this.errorMessage =
        this.normalizeErrorMessage(message) || this.defaultErrorMessage;
      this.hasError = true;
    },
    async handleErrorResponse(response, fallbackMessage) {
      let message = fallbackMessage || this.defaultErrorMessage;
      const contentType = response.headers.get('content-type') || '';

      try {
        if (contentType.includes('application/json')) {
          const payload = await response.json();
          if (payload) {
            if (typeof payload.detail === 'string' && payload.detail.trim()) {
              message = payload.detail;
            } else if (Array.isArray(payload.detail) && payload.detail.length) {
              message = payload.detail.map((item) => item.msg || item).join(', ');
            } else if (typeof payload.message === 'string' && payload.message.trim()) {
              message = payload.message;
            } else if (payload.error) {
              message =
                typeof payload.error === 'string'
                  ? payload.error
                  : JSON.stringify(payload.error);
            }
          }
        } else {
          const text = await response.text();
          if (text && text.trim()) {
            message = text;
          }
        }
      } catch (parseError) {
        console.error('Error parsing response body:', parseError);
      }

      this.setError(message);
    },
    normalizeErrorMessage(rawMessage) {
      if (!rawMessage) {
        return '';
      }

      const sanitized = String(rawMessage);

      if (
        /incorrect api key provided/i.test(sanitized) ||
        /invalid x-api-key/i.test(sanitized) ||
        /api key not valid/i.test(sanitized) ||
        /api_key_invalid/i.test(sanitized) ||
        /unauthorized/i.test(sanitized)
      ) {
        return 'Authentication failed: please verify your API key in the API Keys modal.';
      }

      if (/credit balance is too low/i.test(sanitized)) {
        return 'The provider rejected the request because the account has insufficient credits.';
      }

      return sanitized;
    },
    handleKeysUpdated() {
      // Refresh available providers after keys are updated
      if (this.$refs.modelPicker) {
        this.$refs.modelPicker.fetchAvailableProviders();
      }
    },
    setHasAvailableProviders(hasProviders) {
      this.hasAvailableProviders = hasProviders;
      if (!hasProviders && !this.showApiKeysModal && this.isHostedVersion) {
        this.showApiKeysModal = true;
      }
    },
    handleVoiceTranscript(transcript) {
      // Add the transcribed text to the current input
      this.currentInput = transcript;
      // Focus on the textarea to show the transcribed text
      this.$nextTick(() => {
        const textarea = this.$el.querySelector('.input-textarea textarea');
        if (textarea) {
          textarea.focus();
        }
      });
    },
    handleVoiceError(error) {
      console.error('Voice input error:', error);
      this.setError(`Ошибка голосового ввода: ${error}`);
    },
    // Process management methods
    saveProcessState() {
      if (this.process) {
        this.process.messages = [...this.messages];
        this.process.messageCount = this.messages.length;
        this.process.conversationHasImages = this.conversationHasImages;
        this.process.updatedAt = new Date().toISOString();
        
        // Save to localStorage
        const saved = localStorage.getItem('bpmn_processes');
        if (saved) {
          const processes = JSON.parse(saved);
          const index = processes.findIndex(p => p.id === this.process.id);
          if (index !== -1) {
            processes[index] = this.process;
            localStorage.setItem('bpmn_processes', JSON.stringify(processes));
          }
        }
      }
    },
    loadProcessState() {
      if (this.process && this.process.messages && this.process.messages.length > 0) {
        this.messages = [...this.process.messages];
        this.conversationHasImages = this.process.conversationHasImages || false;
      } else if (this.process && (!this.process.messages || this.process.messages.length === 0)) {
        // If no messages in process, add initial welcome message
        this.messages = [{
          content: "Добро пожаловать в BPMN Assistant! Я могу помочь вам понять и создать BPMN процессы. Давайте начнем с обсуждения ваших потребностей в BPMN или создания нового процесса с нуля. Как бы вы хотели начать?",
          role: "assistant"
        }];
      }
    },
  },
};
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@500&display=swap');

.chat-interface {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 80px);
  max-width: 600px;
  margin: 0 auto;
  overflow: hidden;
}

.sticky-top {
  position: sticky;
  top: 0;
  background-color: white;
  z-index: 1;
  padding: 4px 0;
  border-bottom: 1px solid rgba(0, 0, 0, 0.12);
}

.message-container {
  flex-grow: 1;
  overflow-y: auto;
  padding: 16px;
  min-height: 0;
  max-height: calc(100vh - 200px);
}

.message-list {
  display: flex;
  flex-direction: column;
}

.input-area {
  margin-top: auto;
  padding: 16px;
  background-color: white;
  border-top: 1px solid rgba(0, 0, 0, 0.12);
}

.input-wrapper {
  display: flex;
  flex-direction: column;
  position: relative;
}

.input-controls {
  display: flex;
  align-items: flex-end;
}

.input-container {
  display: flex;
  align-items: flex-end;
  width: 100%;
  max-width: 900px;
  margin: 0 auto;
  background-color: #ffffff;
  border: 2px solid #e5e7eb;
  border-radius: 12px;
  padding: 12px 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  transition: all 0.2s ease;
}

.input-container:focus-within {
  border-color: var(--v-primary-base);
  box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.1);
}

.input-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-right: 8px;
}

.action-button {
  min-width: 32px !important;
  width: 32px !important;
  height: 32px !important;
  border-radius: 6px !important;
  background-color: #f3f4f6 !important;
  border: 1px solid #d1d5db !important;
  color: #374151 !important;
  transition: all 0.2s ease !important;
}

.action-button:hover {
  background-color: #e5e7eb !important;
  border-color: #9ca3af !important;
  color: #1f2937 !important;
}

.input-textarea {
  flex-grow: 1;
  margin: 0 8px;
}

.input-textarea .v-field {
  box-shadow: none !important;
  border: none !important;
  background-color: transparent !important;
}

.input-textarea .v-field__outline {
  display: none !important;
}

.input-textarea .v-field__input {
  color: #111827 !important;
  font-size: 14px !important;
  line-height: 1.5 !important;
  font-weight: 400 !important;
}

.input-textarea .v-field__input::placeholder {
  color: #6b7280 !important;
  opacity: 1 !important;
  font-weight: 400 !important;
}

.app-title {
  font-family: 'Outfit', sans-serif;
  font-size: 1.5rem;
  font-weight: 500;
  letter-spacing: 0.5px;
  background: linear-gradient(45deg, var(--v-primary-base), #666);
  margin-bottom: 0;
}

.input-area.drag-over {
  background-color: #e3f2fd;
  border-color: #2196f3;
}

.image-preview-container {
  display: flex;
  gap: 8px;
  padding: 0 0 8px 0;
  flex-wrap: wrap;
  margin-left: 44px;
}

.image-preview-item {
  position: relative;
  width: 80px;
  height: 80px;
  border-radius: 8px;
  overflow: hidden;
  border: 2px solid #e0e0e0;
}

.preview-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.remove-image-btn {
  position: absolute;
  top: 2px;
  right: 2px;
  background-color: rgba(255, 255, 255, 0.9);
}

.attach-button {
  margin-right: 4px;
}

.send-button {
  background-color: #3b82f6 !important;
  color: white !important;
  border: none !important;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1) !important;
  transition: all 0.2s ease !important;
}

.send-button:hover {
  background-color: #2563eb !important;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15) !important;
}

.send-button:disabled {
  background-color: #9ca3af !important;
  color: #6b7280 !important;
}

.skailab-logo-img {
  height: 48px;
  margin-right: 12px;
}
</style>
