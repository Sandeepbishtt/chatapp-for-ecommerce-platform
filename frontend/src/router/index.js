import { createRouter, createWebHistory } from "vue-router";
import ChatPage from "../views/chatPage.vue"; // adjust path if needed

const routes = [
  {
    path: "/",
    name: "Chat",
    component: ChatPage,
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
