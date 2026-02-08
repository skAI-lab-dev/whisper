export const bpmnAssistantUrl = import.meta.env.VITE_API_BASE_URL || '/api';
export const bpmnLayoutServerUrl = import.meta.env.VITE_LAYOUT_BASE_URL || '/layout';

// Detect if running on hosted version vs local Docker
export const isHostedVersion = false; // Always use local version for development