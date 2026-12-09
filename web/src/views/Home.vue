<script setup lang="ts">
import { useHealth } from "@/composables/useHealth";

const { health, error } = useHealth();
</script>

<template>
  <main class="mx-auto max-w-2xl p-6 space-y-4">
    <h1 class="text-2xl font-semibold">AI Agent Base</h1>
    <p class="text-sm text-gray-500">W1 骨架：前端调通后端健康检查</p>

    <div v-if="health" class="rounded-lg border border-green-200 bg-green-50 p-4">
      <p class="font-medium text-green-700">后端正常</p>
      <pre class="text-xs">{{ health }}</pre>
    </div>
    <div v-else-if="error" class="rounded-lg border border-red-200 bg-red-50 p-4 text-red-600">
      {{ error }}
    </div>
    <div v-else class="text-gray-400">检测中…</div>
  </main>
</template>