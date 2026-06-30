export interface MaterialItem {
  id: number
  type: string
  category: string
  name: string
  png_url: string
  mp4_url: string
}

export interface SlotConfig {
  name: string
  material_type: string
  category_filter: string
  blend_mode: 'screen' | 'normal' | 'overlay' | 'soft_light'
  region: string
  start_time: number
  duration: number
  scale: number
  alpha: number
  offset_x?: number
  offset_y?: number
}

export interface GameWindow {
  x: number
  y: number
  width: number
  height: number
}

export interface TemplateData {
  id?: number
  name?: string
  description?: string
  json_content: {
    duration: number
    fps: number
    canvas: { width: number; height: number }
    game_window: GameWindow
    feather: number
    slots: SlotConfig[]
  }
  game_window?: GameWindow | null
}

export interface BorderItem {
  id: number
  name: string
  file_path: string
  window: { x: number; y: number; w: number; h: number }
  created_at?: string
}

export interface TaskItem {
  task_id: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  phase: string | null
  progress: number
  progress_message: string | null
  output_path: string | null
  error_message: string | null
  config_json?: string
  created_at?: string
}

export interface WsEvent {
  event: 'phase' | 'progress' | 'complete' | 'error' | 'cancelled'
  phase?: string
  progress?: number
  message?: string
  output_path?: string
  download_url?: string
  traceback?: string
}
