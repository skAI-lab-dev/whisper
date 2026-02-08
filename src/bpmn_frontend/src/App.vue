<script>
import Dashboard from './components/Dashboard.vue';
import ProcessWorkspace from './components/ProcessWorkspace.vue';

export default {
  name: 'App',
  components: {
    Dashboard,
    ProcessWorkspace,
  },
  data() {
    return {
      currentView: 'dashboard', // 'dashboard' or 'process'
      currentProcessId: null,
    };
  },
  methods: {
    openProcess(processId) {
      this.currentProcessId = processId;
      this.currentView = 'process';
    },
    backToDashboard() {
      this.currentView = 'dashboard';
      this.currentProcessId = null;
    }
  }
};
</script>

<template>
  <div id="app">
    <Dashboard 
      v-if="currentView === 'dashboard'"
      @open-process="openProcess"
    />
    <ProcessWorkspace 
      v-else-if="currentView === 'process' && currentProcessId"
      :process-id="currentProcessId"
      @back-to-dashboard="backToDashboard"
    />
  </div>
</template>

<style>
#app {
  height: 100vh;
  overflow: hidden;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  padding: 0;
  font-family: 'Roboto', sans-serif;
}
</style>
