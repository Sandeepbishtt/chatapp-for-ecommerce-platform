<template>
  <div style="max-width: 600px; margin: auto; padding: 20px">
    <n-box
      style="
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
      "
    >
      <n-h2 style="margin-bottom: 16px">Chat with Support</n-h2>
      <n-button type="primary" @click="clearChat">Clear Chat</n-button>
    </n-box>
    <!-- Chat Window -->
    <n-card style="height: 400px; overflow-y: auto; margin-bottom: 16px">
      <div v-for="(msg, index) in messages" :key="index" style="margin-bottom: 12px">
        <n-tag
          :type="msg.sender === 'User' ? 'info' : 'default'"
          size="large"
          style="padding: 8px; border-radius: 8px"
        >
          <strong>{{ msg.sender }}:</strong> {{ msg.text }}
        </n-tag>
      </div>
      <!-- Loading indicator -->
      <div v-if="isLoading" style="margin-bottom: 12px">
        <n-tag type="warning" size="large" style="padding: 8px; border-radius: 8px">
          <strong>Bot:</strong> Thinking...
        </n-tag>
      </div>
    </n-card>

    <!-- Input & Send -->
    <div style="display: flex; gap: 8px">
      <n-input
        v-model:value="userMessage"
        placeholder="Type your message..."
        clearable
        :disabled="isLoading"
      />
      <n-button type="primary" @click="send" :loading="isLoading">
        {{ isLoading ? "Sending..." : "Send" }}
      </n-button>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { sendMessage } from "../api/chatPage";

const userMessage = ref("");
const messages = ref([]);
const isLoading = ref(false);

function clearChat() {
  messages.value = [];
}

async function send() {
  if (!userMessage.value || isLoading.value) return;

  // Add user message
  messages.value.push({ sender: "User", text: userMessage.value });
  const currentMessage = userMessage.value;
  userMessage.value = "";

  // Set loading state
  isLoading.value = true;

  try {
    // Call backend with timeout
    const response = await Promise.race([
      sendMessage(currentMessage),
      new Promise(
        (_, reject) => setTimeout(() => reject(new Error("Request timeout")), 30000) // 30 second timeout
      ),
    ]);

    messages.value.push({ sender: "Bot", text: response.reply });
  } catch (error) {
    console.error("Error sending message:", error);
    let errorMessage = "Error connecting to server.";

    if (error.message === "Request timeout") {
      errorMessage = "Request timed out. The server is taking too long to respond.";
    } else if (error.response) {
      errorMessage = `Server error: ${error.response.status}`;
    } else if (error.request) {
      errorMessage = "No response from server. Please check if the backend is running.";
    }

    messages.value.push({ sender: "Bot", text: errorMessage });
  } finally {
    isLoading.value = false;
  }
}
</script>
