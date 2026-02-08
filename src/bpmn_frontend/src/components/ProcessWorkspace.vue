<template>
  <div class="process-workspace">
    <div class="workspace-header">
      <div class="d-flex align-center">
        <v-btn
          @click="$emit('back-to-dashboard')"
          icon="mdi-arrow-left"
          variant="text"
          class="mr-3"
        ></v-btn>
        <img 
          src="/frame.svg" 
          alt="Skailab" 
          class="skailab-logo-img"
        />
        <div class="process-info">
          <h2 class="process-title">{{ process.name }}</h2>
          <div class="process-meta">
            <v-chip 
              :color="process.status === 'completed' ? 'success' : 'primary'"
              size="small"
            >
              {{ process.status === 'completed' ? 'Завершен' : 'В работе' }}
            </v-chip>
            <span class="message-count">{{ process.messageCount }} сообщений</span>
          </div>
        </div>
      </div>
      
      <div class="workspace-actions">
        <v-tooltip text="Скачать BPMN" location="bottom" v-if="process.bpmnXml">
          <template v-slot:activator="{ props }">
            <v-btn
              v-bind="props"
              @click="downloadBpmn"
              icon="mdi-download"
              variant="text"
              size="medium"
              color="primary"
              class="mr-2"
            ></v-btn>
          </template>
        </v-tooltip>
        
        <v-btn
          v-if="process.status !== 'completed'"
          @click="completeProcess"
          color="success"
          variant="elevated"
          size="small"
          class="complete-process-btn"
        >
          <v-icon start>mdi-check-circle</v-icon>
          Завершить процесс
        </v-btn>
        
        <v-chip
          v-else
          color="success"
          variant="flat"
          size="small"
          class="completed-chip"
        >
          <v-icon start>mdi-check-circle</v-icon>
          Завершен
        </v-chip>
      </div>
    </div>

    <div class="workspace-content">
      <div class="chat-container">
        <ChatInterface
          :process="process"
          @bpmn-xml-received="handleBpmnXml"
          @bpmn-json-received="handleBpmnJson"
          @download="downloadBpmn"
          :isDownloadReady="!!process.bpmnXml"
        />
      </div>
      <div class="canvas-container">
        <div id="canvas" @dragover.prevent @drop="handleDrop"></div>
      </div>
    </div>
  </div>
</template>

<script>
import ChatInterface from './ChatInterface.vue';
import BpmnModeler from 'bpmn-js/lib/Modeler';
import { bpmnAssistantUrl, bpmnLayoutServerUrl } from '../config';
import { getApiKeys } from '../utils/apiKeys';

export default {
  name: 'ProcessWorkspace',
  components: {
    ChatInterface,
  },
  props: {
    processId: {
      type: String,
      required: true
    }
  },
  data() {
    return {
      process: null,
      bpmnViewer: null,
    };
  },
  mounted() {
    this.loadProcess();
    this.$nextTick(() => {
      this.initBpmnViewer();
    });
  },
  beforeUnmount() {
    if (this.bpmnViewer) {
      this.bpmnViewer.destroy();
    }
  },
  methods: {
    loadProcess() {
      const saved = localStorage.getItem('bpmn_processes');
      if (saved) {
        const processes = JSON.parse(saved);
        this.process = processes.find(p => p.id === this.processId);
        if (!this.process) {
          this.$emit('back-to-dashboard');
        }
      }
    },
    saveProcess() {
      const saved = localStorage.getItem('bpmn_processes');
      if (saved) {
        const processes = JSON.parse(saved);
        const index = processes.findIndex(p => p.id === this.processId);
        if (index !== -1) {
          processes[index] = { ...this.process, updatedAt: new Date().toISOString() };
          localStorage.setItem('bpmn_processes', JSON.stringify(processes));
        }
      }
    },
    initBpmnViewer() {
      this.bpmnViewer = new BpmnModeler({
        container: '#canvas',
      });
      
      // Remove watermark
      this.removeWatermark();
      
      // Load process BPMN if exists
      if (this.process && this.process.bpmnXml) {
        this.loadProcessBpmn();
      }
    },
    removeWatermark() {
      const removeWatermarkElements = () => {
        const selectors = [
          '.djs-powered-by',
          '[class*="powered-by"]',
          '[class*="powered"]',
          '.bjs-powered-by',
          'a[href*="bpmn.io"]',
          'a[href*="camunda"]'
        ];
        
        selectors.forEach(selector => {
          const elements = document.querySelectorAll(selector);
          elements.forEach(el => {
            if (el && el.parentNode) {
              el.parentNode.removeChild(el);
            }
          });
        });
      };

      removeWatermarkElements();
      const interval = setInterval(removeWatermarkElements, 100);
      setTimeout(() => clearInterval(interval), 10000);
    },
    loadProcessBpmn() {
      if (this.process.bpmnXml) {
        this.bpmnViewer.importXML(this.process.bpmnXml).then(() => {
          this.bpmnViewer.get('canvas').zoom('fit-viewport');
        }).catch(err => {
          console.error('Failed to load process BPMN:', err);
        });
      }
    },
    handleBpmnXml(bpmnXml) {
      this.process.bpmnXml = bpmnXml;
      this.saveProcess();
      
      if (this.bpmnViewer) {
        this.processDiagram(bpmnXml).then(layoutedXml => {
          if (layoutedXml) {
            this.bpmnViewer.importXML(layoutedXml).then(() => {
              this.bpmnViewer.get('canvas').zoom('fit-viewport');
            });
          }
        });
      }
    },
    handleBpmnJson(bpmnJson) {
      this.process.bpmnJson = bpmnJson;
      this.saveProcess();
    },
    async processDiagram(bpmnDiagram) {
      try {
        const response = await fetch(`${bpmnLayoutServerUrl}/process-bpmn`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ bpmnXml: bpmnDiagram }),
        });

        if (!response.ok) {
          throw new Error('Network response was not ok');
        }

        const { layoutedXml } = await response.json();
        return layoutedXml;
      } catch (error) {
        console.error('Failed to process the diagram:', error);
        return bpmnDiagram; // Return original if layout fails
      }
    },
    async downloadBpmn() {
      if (this.bpmnViewer && this.process.bpmnXml) {
        const { xml } = await this.bpmnViewer.saveXML();
        const blob = new Blob([xml], { type: 'text/xml' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${this.process.name}.bpmn`;
        a.click();
      }
    },
    completeProcess() {
      this.process.status = 'completed';
      this.saveProcess();
    },
    handleDrop(event) {
      event.preventDefault();
      if (event.dataTransfer.items) {
        for (let i = 0; i < event.dataTransfer.items.length; i++) {
          if (event.dataTransfer.items[i].kind === 'file') {
            const file = event.dataTransfer.items[i].getAsFile();
            if (file.name.endsWith('.bpmn')) {
              const reader = new FileReader();
              reader.onload = async (e) => {
                const xmlContent = e.target.result;
                try {
                  await this.bpmnViewer.importXML(xmlContent);
                  this.bpmnViewer.get('canvas').zoom('fit-viewport');
                  this.process.bpmnXml = xmlContent;
                  this.saveProcess();
                } catch (err) {
                  console.error('Failed to import BPMN diagram:', err);
                }
              };
              reader.readAsText(file);
            }
          }
        }
      }
    }
  }
};
</script>

<style scoped>
.process-workspace {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.workspace-header {
  background: white;
  padding: 16px 24px;
  border-bottom: 1px solid #e0e0e0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.process-info {
  margin-left: 16px;
}

.process-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #333;
}

.process-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 4px;
}

.message-count {
  color: #666;
  font-size: 14px;
}

.workspace-actions {
  display: flex;
  align-items: center;
}

.workspace-content {
  flex: 1;
  display: flex;
  height: calc(100vh - 80px);
}

.chat-container {
  flex: 3;
  min-width: 0;
}

.canvas-container {
  flex: 4;
  border: 2px solid #e0e0e0;
  position: relative;
}

#canvas {
  width: 100%;
  height: 100%;
}

.skailab-logo-img {
  height: 48px;
  margin-right: 12px;
}

.complete-process-btn {
  font-weight: 600;
  text-transform: none;
  letter-spacing: 0.5px;
  box-shadow: 0 2px 8px rgba(76, 175, 80, 0.3);
  transition: all 0.2s ease;
}

.complete-process-btn:hover {
  box-shadow: 0 4px 12px rgba(76, 175, 80, 0.4);
  transform: translateY(-1px);
}

.completed-chip {
  font-weight: 600;
  letter-spacing: 0.5px;
}

@media (min-width: 1800px) {
  .chat-container {
    flex: 2;
  }
  .canvas-container {
    flex: 5;
  }
}
</style>
