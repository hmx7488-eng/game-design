import { ref } from 'vue'

export function useVideoPreview() {
  const playing = ref(false)
  const currentTime = ref(0)
  const duration = ref(0)

  function onTimeUpdate(event: Event) {
    const el = event.target as HTMLVideoElement
    currentTime.value = el.currentTime
    duration.value = el.duration || 0
  }

  return { playing, currentTime, duration, onTimeUpdate }
}
