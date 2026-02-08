<template>
  <div class="dashboard">
    <div class="dashboard-header">
      <div class="d-flex align-center">
        <img 
          src="/frame.svg" 
          alt="Skailab" 
          class="skailab-logo-img"
        />
        <h1 class="dashboard-title">Управление процессами</h1>
      </div>
    </div>

    <div class="dashboard-content">
      <div class="processes-grid">
        <div 
          v-for="process in processes" 
          :key="process.id"
          class="process-card"
          @click="openProcess(process.id)"
        >
          <div class="process-header">
            <h3 class="process-name">{{ process.name }}</h3>
            <div class="process-actions">
              <v-btn
                @click.stop="editProcessName(process.id)"
                icon="mdi-pencil"
                variant="text"
                size="small"
                color="grey"
              ></v-btn>
              <v-btn
                @click.stop="deleteProcess(process.id)"
                icon="mdi-delete"
                variant="text"
                size="small"
                color="error"
              ></v-btn>
            </div>
          </div>
          
          <div class="process-info">
            <div class="process-status">
              <v-chip 
                :color="process.status === 'completed' ? 'success' : 'primary'"
                size="small"
              >
                {{ process.status === 'completed' ? 'Завершен' : 'В работе' }}
              </v-chip>
            </div>
            
            <div class="process-stats">
              <span class="stat">
                <v-icon size="small" class="mr-1">mdi-message</v-icon>
                {{ process.messageCount }} сообщений
              </span>
              <span class="stat">
                <v-icon size="small" class="mr-1">mdi-calendar</v-icon>
                {{ formatDate(process.updatedAt) }}
              </span>
            </div>
          </div>
        </div>

        <!-- Кнопка создания нового процесса -->
        <div class="create-process-card" @click="createNewProcess">
          <div class="create-content">
            <v-icon size="large" color="primary">mdi-plus</v-icon>
            <h3>Создать новый процесс</h3>
            <p>Начните описывать новый бизнес-процесс</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Диалог переименования -->
    <v-dialog v-model="showRenameDialog" max-width="400">
      <v-card>
        <v-card-title>Переименовать процесс</v-card-title>
        <v-card-text>
          <v-text-field
            v-model="newProcessName"
            label="Название процесса"
            variant="outlined"
            @keydown.enter="confirmRename"
          ></v-text-field>
        </v-card-text>
        <v-card-actions>
          <v-spacer></v-spacer>
          <v-btn @click="showRenameDialog = false">Отмена</v-btn>
          <v-btn @click="confirmRename" color="primary">Сохранить</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </div>
</template>

<script>
export default {
  name: 'Dashboard',
  data() {
    return {
      processes: [],
      showRenameDialog: false,
      editingProcessId: null,
      newProcessName: '',
    };
  },
  mounted() {
    this.loadProcesses();
  },
  methods: {
    loadProcesses() {
      const saved = localStorage.getItem('bpmn_processes');
      if (saved) {
        this.processes = JSON.parse(saved);
      }
    },
    saveProcesses() {
      localStorage.setItem('bpmn_processes', JSON.stringify(this.processes));
    },
    createNewProcess() {
      const newProcess = {
        id: Date.now().toString(),
        name: `Процесс ${this.processes.length + 1}`,
        status: 'in_progress',
        messageCount: 0,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        messages: [],
        bpmnXml: '',
        bpmnJson: null
      };
      
      this.processes.unshift(newProcess);
      this.saveProcesses();
      this.openProcess(newProcess.id);
    },
    openProcess(processId) {
      this.$emit('open-process', processId);
    },
    editProcessName(processId) {
      const process = this.processes.find(p => p.id === processId);
      if (process) {
        this.editingProcessId = processId;
        this.newProcessName = process.name;
        this.showRenameDialog = true;
      }
    },
    confirmRename() {
      if (this.editingProcessId && this.newProcessName.trim()) {
        const process = this.processes.find(p => p.id === this.editingProcessId);
        if (process) {
          process.name = this.newProcessName.trim();
          process.updatedAt = new Date().toISOString();
          this.saveProcesses();
        }
      }
      this.showRenameDialog = false;
      this.editingProcessId = null;
      this.newProcessName = '';
    },
    deleteProcess(processId) {
      if (confirm('Вы уверены, что хотите удалить этот процесс?')) {
        this.processes = this.processes.filter(p => p.id !== processId);
        this.saveProcesses();
      }
    },
    formatDate(dateString) {
      const date = new Date(dateString);
      return date.toLocaleDateString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    }
  }
};
</script>

<style scoped>
.dashboard {
  min-height: 100vh;
  background-color: #f5f5f5;
}

.dashboard-header {
  background: white;
  padding: 20px;
  border-bottom: 1px solid #e0e0e0;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.dashboard-title {
  margin-left: 16px;
  color: #333;
  font-weight: 500;
}

.dashboard-content {
  padding: 24px;
}

.processes-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.process-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  cursor: pointer;
  transition: all 0.2s ease;
  border: 2px solid transparent;
}

.process-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0,0,0,0.15);
  border-color: #2196f3;
}

.process-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.process-name {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin: 0;
  flex: 1;
}

.process-actions {
  display: flex;
  gap: 4px;
}

.process-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.process-stats {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stat {
  display: flex;
  align-items: center;
  color: #666;
  font-size: 14px;
}

.create-process-card {
  background: white;
  border: 2px dashed #2196f3;
  border-radius: 12px;
  padding: 40px 20px;
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 200px;
}

.create-process-card:hover {
  background-color: #f3f9ff;
  border-color: #1976d2;
}

.create-content {
  text-align: center;
  color: #2196f3;
}

.create-content h3 {
  margin: 12px 0 8px 0;
  font-size: 18px;
  font-weight: 600;
}

.create-content p {
  margin: 0;
  font-size: 14px;
  opacity: 0.8;
}

.skailab-logo-img {
  height: 48px;
  margin-right: 12px;
}
</style>
