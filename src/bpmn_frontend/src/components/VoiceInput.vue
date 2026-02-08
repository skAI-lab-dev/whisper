<template>
  <div class="voice-input">
    <v-tooltip :text="isRecording ? 'Остановить запись' : 'Голосовой ввод'" location="top">
      <template v-slot:activator="{ props }">
        <v-btn
          v-bind="props"
          @click="toggleRecording"
          :disabled="isProcessing"
          :color="isRecording ? 'error' : 'grey-darken-1'"
          :icon="isRecording ? 'mdi-stop' : 'mdi-microphone'"
          variant="text"
          size="small"
          class="action-button"
          :class="{ 'recording': isRecording }"
        >
        </v-btn>
      </template>
    </v-tooltip>
    
    <div v-if="isRecording" class="recording-indicator">
      <v-progress-circular
        indeterminate
        color="error"
        size="16"
        width="2"
        class="mr-2"
      ></v-progress-circular>
      <span class="recording-text">Запись...</span>
    </div>
    
    <div v-if="isProcessing" class="processing-indicator">
      <v-progress-circular
        indeterminate
        color="primary"
        size="16"
        width="2"
        class="mr-2"
      ></v-progress-circular>
      <span class="processing-text">Обработка...</span>
    </div>
  </div>
</template>

<script>
import { bpmnAssistantUrl } from '../config';

export default {
  name: 'VoiceInput',
  props: {
    disabled: {
      type: Boolean,
      default: false
    }
  },
  data() {
    return {
      isRecording: false,
      isProcessing: false,
      mediaRecorder: null,
      audioChunks: [],
      stream: null
    };
  },
  methods: {
    async toggleRecording() {
      if (this.isRecording) {
        await this.stopRecording();
      } else {
        await this.startRecording();
      }
    },
    
    async startRecording() {
      try {
        this.stream = await navigator.mediaDevices.getUserMedia({ 
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            sampleRate: 44100
          } 
        });
        
        this.mediaRecorder = new MediaRecorder(this.stream, {
          mimeType: 'audio/webm;codecs=opus'
        });
        
        this.audioChunks = [];
        
        this.mediaRecorder.ondataavailable = (event) => {
          if (event.data.size > 0) {
            this.audioChunks.push(event.data);
          }
        };
        
        this.mediaRecorder.onstop = () => {
          this.processAudio();
        };
        
        this.mediaRecorder.start();
        this.isRecording = true;
        
      } catch (error) {
        console.error('Ошибка при запуске записи:', error);
        this.$emit('error', 'Не удалось получить доступ к микрофону');
      }
    },
    
    async stopRecording() {
      if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
        this.mediaRecorder.stop();
        this.isRecording = false;
        
        // Stop all tracks
        if (this.stream) {
          this.stream.getTracks().forEach(track => track.stop());
        }
      }
    },
    
    async processAudio() {
      if (this.audioChunks.length === 0) {
        this.$emit('error', 'Аудио не записано');
        return;
      }
      
      this.isProcessing = true;
      
      try {
        const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
        const formData = new FormData();
        formData.append('audio_file', audioBlob, 'recording.webm');
        
        const response = await fetch(`${bpmnAssistantUrl}/transcribe_audio`, {
          method: 'POST',
          body: formData
        });
        
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const result = await response.json();
        
        if (result.transcript) {
          this.$emit('transcript', result.transcript);
        } else {
          this.$emit('error', 'Не удалось распознать речь');
        }
        
      } catch (error) {
        console.error('Ошибка при обработке аудио:', error);
        this.$emit('error', 'Ошибка при обработке аудио');
      } finally {
        this.isProcessing = false;
        this.audioChunks = [];
      }
    }
  },
  
  beforeUnmount() {
    if (this.isRecording) {
      this.stopRecording();
    }
  }
};
</script>

<style scoped>
.voice-input {
  display: flex;
  align-items: center;
  gap: 8px;
}

.voice-btn {
  transition: all 0.3s ease;
}

.voice-btn.recording {
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.1);
  }
  100% {
    transform: scale(1);
  }
}

.recording-indicator,
.processing-indicator {
  display: flex;
  align-items: center;
  font-size: 12px;
  color: #666;
}

.recording-text {
  color: #f44336;
  font-weight: 500;
}

.processing-text {
  color: #2196f3;
  font-weight: 500;
}
</style>
