import { onUnmounted, ref, onMounted } from 'vue';
import { getJSON } from "@/api/client";

type Health = {
    status: string;
    db: string;
    env: string
}

export function useHealth(intervalMs = 5000) {
    const health = ref<Health | null>(null);
    const error = ref<string | null>(null);
    let timer: number | undefined;

    async function check() {
        try {
        health.value = await getJSON<Health>("/health");
        error.value = null;
        } catch (e) {
        error.value = e instanceof Error ? e.message : "unknown error";
        }
    }

    onMounted(() => {
        check();
        timer = window.setInterval(check, intervalMs);
    })
    onUnmounted(() => window.clearInterval(timer));

    // 需要返回 health 或 错误
    return { health, error };
}
