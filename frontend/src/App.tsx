import { useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowLeft,
  AudioLines,
  CircleAlert,
  Download,
  Trash2,
  FileAudio,
  FolderKanban,
  BarChart3,
  LogOut,
  LoaderCircle,
  Pencil,
  Play,
  Plus,
  RefreshCw,
  Search,
  Settings2,
  ShieldCheck,
  Sparkles,
  UserCog,
  Users,
  X,
} from 'lucide-react'

type BeatStatus = 'pending' | 'queued' | 'generating' | 'completed' | 'failed'
type JobStatus = 'pending' | 'processing' | 'completed' | 'failed'
type UserRole = 'admin' | 'user'

type AuthUser = {
  id: string
  username: string
  role: UserRole
  active: boolean
  created_at: string
  updated_at: string
}

type LoginResponse = {
  token: string
  user: AuthUser
}

type UsageSummaryItem = {
  date: string
  user_id?: string | null
  username?: string | null
  drama_id?: string | null
  drama_name?: string | null
  provider: string
  characters: number
  cost: number
  request_count: number
}

type UsageSummaryResponse = {
  items: UsageSummaryItem[]
  total_characters: number
  total_cost: number
  total_request_count: number
}

type CharacterProfile = {
  name: string
  gender: string
  age: number | null
  auto_voice: string | null
  selected_voice: string | null
  locked: boolean
  is_narration: boolean
  slot_id?: string | null
  provider?: string | null
  provider_voice_id?: string | null
  provider_voice_name?: string | null
  binding_source?: string | null
}

type Beat = {
  beat: number
  speaker: string
  text: string
  voice_id: string | null
  provider?: string | null
  slot_id?: string | null
  file?: string | null
  status: BeatStatus
  retries: number
  error?: string | null
  duration_sec?: number | null
  output_url?: string | null
}

type VoiceSlot = {
  id: string
  label: string
  gender: string
  age_group: string
  fallback_voice_name: string
  note?: string | null
}

type VoiceLibraryItem = {
  provider: string
  voice_id: string
  voice_name: string
  gender: string
  age?: string | null
  language: string
  languages: string[]
  style?: string | null
  category?: string | null
  emotions: string[]
  resource_id?: string | null
  recommended: boolean
}

type TtsProviderConfig = {
  id: string
  label: string
  enabled: boolean
  is_default: boolean
  endpoint?: string | null
  resource_id?: string | null
  model_name?: string | null
  description?: string | null
  supports_voice_listing: boolean
  supports_preview: boolean
  price_per_1k_chars: number
}

type VoicePoolItem = {
  pool_item_id: string
  provider: string
  voice_id: string
  voice_name?: string | null
  resource_id?: string | null
  speech_rate?: number | null
  volume?: number | null
  enabled: boolean
  note?: string | null
}

type VoicePool = {
  slot_id: string
  label: string
  gender: string
  age_group: string
  fallback_voice_name: string
  note?: string | null
  items: VoicePoolItem[]
}

type TtsConfig = {
  providers: TtsProviderConfig[]
  defaults: {
    speech_rate: number | null
  }
  rules: {
    romance_male_min_young: boolean
  }
  voice_pools: Record<string, VoicePool>
}

type ParseResponse = {
  episode: string
  drama_id?: string | null
  episode_id?: string | null
  beats: Beat[]
  characters: Record<string, CharacterProfile>
  warnings: string[]
}

type JobSnapshot = {
  job_id: string
  episode: string
  drama_id?: string | null
  episode_id?: string | null
  status: JobStatus
  progress: number
  completed: number
  total: number
  download_url?: string | null
  error?: string | null
  voices: Record<string, string>
  beats: Beat[]
  characters: Record<string, CharacterProfile>
}

type DramaBinding = {
  character_name: string
  slot_id: string
  provider?: string | null
  voice_id: string
  voice_name?: string | null
  resource_id?: string | null
  speech_rate?: number | null
  volume?: number | null
  locked: boolean
  is_narration: boolean
}

type DramaProjectSummary = {
  id: string
  name: string
  description?: string | null
  owner_user_id?: string | null
  owner_username?: string | null
  created_at: string
  updated_at: string
  character_count: number
  episode_count: number
  has_narration_binding: boolean
}

type DramaProjectUpdateRequest = {
  name?: string
  description?: string | null
}

type DramaProject = {
  id: string
  name: string
  description?: string | null
  owner_user_id?: string | null
  owner_username?: string | null
  created_at: string
  updated_at: string
  character_bindings: Record<string, DramaBinding>
}

type DramaBindingListResponse = {
  drama: DramaProject
  bindings: DramaBinding[]
}

type DramaEpisode = {
  id: string
  drama_id: string
  episode: string
  name?: string | null
  script_text: string
  content_tags: string[]
  created_at: string
  updated_at: string
  last_parse?: ParseResponse | null
  last_job?: JobSnapshot | null
}

type DramaEpisodeSummary = {
  id: string
  drama_id: string
  episode: string
  name?: string | null
  created_at: string
  updated_at: string
  has_script: boolean
  beat_count: number
  last_job_status?: JobStatus | null
}

type DramaEpisodeListResponse = {
  drama: DramaProject
  episodes: DramaEpisodeSummary[]
}

type MusicTaskStatus = 'preparing' | 'queued' | 'running' | 'streaming' | 'succeeded' | 'failed' | 'timeouted' | 'cancelled'

type BgmCategory = {
  id: string
  label: string
  description: string
  use_cases: string[]
  prompt_focus: string[]
  tempo_hint?: string | null
  energy_hint?: string | null
  preview_prompt?: string | null
}

type BgmChoice = {
  index: number
  id?: string | null
  duration_ms?: number | null
  remote_mp3_url?: string | null
  remote_flac_url?: string | null
  remote_wav_url?: string | null
  stream_url?: string | null
  file_name?: string | null
  local_mp3_url?: string | null
  local_mp3_path?: string | null
}

type BgmJob = {
  id: string
  remote_task_id: string
  owner_user_id?: string | null
  owner_username?: string | null
  title: string
  category_id: string
  category_label: string
  scene_description?: string | null
  prompt_extra?: string | null
  prompt_final: string
  versions: number
  model_requested: string
  model_actual?: string | null
  status: MusicTaskStatus
  created_at: string
  updated_at: string
  finished_at?: string | null
  failed_reason?: string | null
  trace_id?: string | null
  choices: BgmChoice[]
}

type BgmLibraryItem = {
  id: string
  job_id: string
  choice_index: number
  choice_id?: string | null
  owner_user_id?: string | null
  owner_username?: string | null
  title: string
  job_title: string
  category_id: string
  category_label: string
  scene_description?: string | null
  prompt_final: string
  duration_ms?: number | null
  created_at: string
  updated_at: string
  finished_at?: string | null
  file_name?: string | null
  remote_mp3_url?: string | null
  remote_flac_url?: string | null
  remote_wav_url?: string | null
  local_mp3_url?: string | null
  local_mp3_path?: string | null
}

type CharacterRowState = {
  name: string
  gender: string
  age: number | null
  slotId: string
  voiceId: string
  effectiveVoiceId: string
  voiceName: string
  provider: string
  locked: boolean
  isNarration: boolean
  bindingSource: string
  initialVoiceId: string
  initialProvider: string
  initialLocked: boolean
}

type PageTab = 'workspace' | 'music' | 'config' | 'users' | 'usage'
type WorkspaceView = 'dramas' | 'episodes' | 'editor'
type MusicBrowseView = 'library' | 'history'
type VoicePickerState = {
  slotId: string
  selectedVoiceIds: string[]
  keyword: string
  gender: 'all' | 'male' | 'female'
} | null

const DEFAULT_SCRIPT = ''

const AGE_RULES = [
  { key: 'teen', label: 'teen', range: '13-17 岁' },
  { key: 'young', label: 'young', range: '18-29 岁' },
  { key: 'middle', label: 'middle', range: '30-49 岁' },
  { key: 'old', label: 'old', range: '50+ 岁' },
]

const API_BASE = `${import.meta.env.BASE_URL.replace(/\/$/, '')}/api`
const AUTH_TOKEN_KEY = 'tts_mvp_auth_token'

let authToken = window.localStorage.getItem(AUTH_TOKEN_KEY) ?? ''

function setAuthToken(token: string | null) {
  authToken = token ?? ''
  if (token) {
    window.localStorage.setItem(AUTH_TOKEN_KEY, token)
  } else {
    window.localStorage.removeItem(AUTH_TOKEN_KEY)
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (authToken) {
    headers.Authorization = `Bearer ${authToken}`
  }
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      ...headers,
      ...(options?.headers ?? {}),
    },
    ...options,
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    if (response.status === 401) {
      setAuthToken(null)
      window.dispatchEvent(new CustomEvent('tts-auth-expired'))
    }
    throw new Error(payload.detail ?? '请求失败')
  }
  return response.json() as Promise<T>
}

async function downloadApiFile(path: string, fallbackFileName: string) {
  const headers: Record<string, string> = {}
  if (authToken) {
    headers.Authorization = `Bearer ${authToken}`
  }
  const response = await fetch(`${API_BASE}${path}`, {
    headers,
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    if (response.status === 401) {
      setAuthToken(null)
      window.dispatchEvent(new CustomEvent('tts-auth-expired'))
    }
    throw new Error(payload.detail ?? '下载失败')
  }

  const blob = await response.blob()
  const disposition = response.headers.get('content-disposition') ?? ''
  const matchedFileName = disposition.match(/filename=\"?([^\";]+)\"?/)
  const fileName = matchedFileName?.[1] ?? fallbackFileName
  const objectUrl = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = fileName
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(objectUrl)
}

function normalizeTags(input: string): string[] {
  return input
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`
}

function todayString(): string {
  return new Date().toISOString().slice(0, 10)
}

function formatCost(value: number): string {
  return Number(value || 0).toFixed(4)
}

function statusTone(status: BeatStatus | JobStatus | MusicTaskStatus): string {
  if (status === 'completed' || status === 'succeeded') return 'good'
  if (status === 'failed') return 'bad'
  if (status === 'cancelled' || status === 'timeouted') return 'bad'
  if (status === 'generating' || status === 'processing' || status === 'running' || status === 'streaming') return 'working'
  return 'idle'
}

function formatBindingSource(value: string): string {
  if (value === 'project') return '已绑定'
  if (value === 'new') return '本次新绑定'
  if (value === 'override') return '手动指定'
  if (value === 'unbound') return '首次生成后固定'
  return '预览'
}

function formatMusicStatus(value: MusicTaskStatus): string {
  if (value === 'preparing') return '准备中'
  if (value === 'queued') return '排队中'
  if (value === 'running') return '生成中'
  if (value === 'streaming') return '流式生成'
  if (value === 'succeeded') return '已完成'
  if (value === 'failed') return '失败'
  if (value === 'timeouted') return '超时'
  if (value === 'cancelled') return '已取消'
  return value
}

function formatDurationMs(value?: number | null): string {
  if (!value) return '--'
  const totalSeconds = Math.round(value / 1000)
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  return `${minutes}:${String(seconds).padStart(2, '0')}`
}

function buildBgmMediaUrl(url?: string | null, options?: { download?: boolean }): string | undefined {
  if (!url) return undefined
  if (!options?.download) return url

  const resolved = new URL(url, window.location.origin)
  if (resolved.pathname.startsWith('/api/bgm/jobs/') && resolved.pathname.includes('/files/')) {
    resolved.searchParams.set('download', '1')
  }
  return resolved.toString()
}

function formatDateTime(value?: string | null): string {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN')
}

function toCharacterRows(characters: Record<string, CharacterProfile>): CharacterRowState[] {
  return Object.values(characters)
    .map((character) => {
      const voiceId = character.provider_voice_id ?? character.selected_voice ?? character.auto_voice ?? ''
      const provider = character.provider ?? 'volcengine'
      const locked = true
      return {
        name: character.name,
        gender: character.gender,
        age: character.age,
        slotId: character.slot_id ?? character.auto_voice ?? '',
        voiceId,
        effectiveVoiceId: voiceId,
        voiceName: character.provider_voice_name ?? '',
        provider,
        locked,
        isNarration: character.is_narration,
        bindingSource: character.binding_source ?? 'preview',
        initialVoiceId: voiceId,
        initialProvider: provider,
        initialLocked: locked,
      }
    })
    .sort((a, b) => {
      const sourceRank = (value: string) => {
        if (value === 'project' || value === 'override') return 0
        if (value === 'new') return 1
        if (value === 'unbound') return 2
        return 3
      }
      const rankDiff = sourceRank(a.bindingSource) - sourceRank(b.bindingSource)
      if (rankDiff !== 0) return rankDiff
      if (a.isNarration && !b.isNarration) return 1
      if (!a.isNarration && b.isNarration) return -1
      return a.name.localeCompare(b.name)
    })
}

function applyBeatVoicePreview(beats: Beat[], characters: CharacterRowState[]): Beat[] {
  const voiceBySpeaker = new Map(characters.map((character) => [character.name, character.voiceId]))
  const slotBySpeaker = new Map(characters.map((character) => [character.name, character.slotId]))
  const providerBySpeaker = new Map(characters.map((character) => [character.name, character.provider]))
  return beats.map((beat) => ({
    ...beat,
    voice_id: voiceBySpeaker.get(beat.speaker) ?? beat.voice_id,
    slot_id: slotBySpeaker.get(beat.speaker) ?? beat.slot_id,
    provider: providerBySpeaker.get(beat.speaker) ?? beat.provider,
  }))
}

function poolItemsForCharacter(character: CharacterRowState, config: TtsConfig | null): VoicePoolItem[] {
  if (!config) return []
  const pool = config.voice_pools[character.slotId]
  if (!pool) return []
  return pool.items.filter((item) => item.enabled)
}

function getCharacterVisibleVoiceId(character: CharacterRowState, config: TtsConfig | null): string {
  const items = poolItemsForCharacter(character, config)
  if (!items.length) return character.voiceId
  if (items.some((item) => item.voice_id === character.voiceId)) {
    return character.voiceId
  }
  return items[0]?.voice_id ?? character.voiceId
}

function resolvePoolPreviewSelections(rows: CharacterRowState[], config: TtsConfig | null): CharacterRowState[] {
  if (!config) return rows.map((row) => ({ ...row, effectiveVoiceId: row.voiceId }))
  const used = new Set<string>()
  const primary = rows.find((row) => !row.isNarration)
  let primaryVoiceId = ''
  const sortedRows = [...rows].sort((a, b) => {
    if (a.name === primary?.name) return -1
    if (b.name === primary?.name) return 1
    if (a.isNarration && !b.isNarration) return 1
    if (!a.isNarration && b.isNarration) return -1
    return a.name.localeCompare(b.name)
  })

  const resolved = new Map<string, CharacterRowState>()
  for (const row of sortedRows) {
    const items = poolItemsForCharacter(row, config)
    if (!items.length) {
      resolved.set(row.name, { ...row, effectiveVoiceId: row.voiceId })
      continue
    }

    if (row.bindingSource === 'project' || row.bindingSource === 'override') {
      const visibleVoiceId = getCharacterVisibleVoiceId(row, config)
      used.add(visibleVoiceId)
      if (!row.isNarration && !primaryVoiceId && row.name === primary?.name) {
        primaryVoiceId = visibleVoiceId
      }
      const match = items.find((item) => item.voice_id === visibleVoiceId)
      resolved.set(row.name, {
        ...row,
        effectiveVoiceId: visibleVoiceId,
        voiceName: match?.voice_name ?? row.voiceName,
        provider: match?.provider ?? row.provider,
      })
      continue
    }

    let candidates = items.filter((item) => !used.has(item.voice_id))
    if (row.isNarration && primaryVoiceId) {
      candidates = candidates.filter((item) => item.voice_id !== primaryVoiceId)
    }
    if (!candidates.length) {
      candidates = items.filter((item) => (row.isNarration ? item.voice_id !== primaryVoiceId : true))
    }
    if (!candidates.length) {
      candidates = items
    }
    const chosen = candidates[0]
    used.add(chosen.voice_id)
    if (!row.isNarration && row.name === primary?.name) {
      primaryVoiceId = chosen.voice_id
    }
    resolved.set(row.name, {
      ...row,
      voiceId: chosen.voice_id,
      effectiveVoiceId: chosen.voice_id,
      voiceName: chosen.voice_name ?? '',
      provider: chosen.provider ?? row.provider,
      initialVoiceId: chosen.voice_id,
      initialProvider: chosen.provider ?? row.provider,
      initialLocked: row.locked,
    })
  }

  return rows.map((row) => resolved.get(row.name) ?? { ...row, effectiveVoiceId: row.voiceId })
}

function buildVoiceUsage(characters: CharacterRowState[]) {
  const usage = new Map<string, string[]>()
  for (const character of characters) {
    if (!character.effectiveVoiceId) continue
    const names = usage.get(character.effectiveVoiceId) ?? []
    names.push(character.name)
    usage.set(character.effectiveVoiceId, names)
  }
  return usage
}

export default function App() {
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const editorPanelRef = useRef<HTMLElement | null>(null)
  const [authChecked, setAuthChecked] = useState(false)
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null)
  const [loginUsername, setLoginUsername] = useState('')
  const [loginPassword, setLoginPassword] = useState('')
  const [users, setUsers] = useState<AuthUser[]>([])
  const [newUsername, setNewUsername] = useState('')
  const [newUserPassword, setNewUserPassword] = useState('')
  const [newUserRole, setNewUserRole] = useState<UserRole>('user')
  const [usageSummary, setUsageSummary] = useState<UsageSummaryResponse | null>(null)
  const [usageStartDate, setUsageStartDate] = useState(todayString())
  const [usageEndDate, setUsageEndDate] = useState(todayString())
  const [currentTab, setCurrentTab] = useState<PageTab>('workspace')
  const [workspaceView, setWorkspaceView] = useState<WorkspaceView>('dramas')
  const [voiceSlots, setVoiceSlots] = useState<VoiceSlot[]>([])
  const [config, setConfig] = useState<TtsConfig | null>(null)
  const [availableVoices, setAvailableVoices] = useState<VoiceLibraryItem[]>([])
  const [bgmCategories, setBgmCategories] = useState<BgmCategory[]>([])
  const [bgmJobs, setBgmJobs] = useState<BgmJob[]>([])
  const [bgmLibraryItems, setBgmLibraryItems] = useState<BgmLibraryItem[]>([])
  const [selectedBgmJob, setSelectedBgmJob] = useState<BgmJob | null>(null)
  const [bgmTitle, setBgmTitle] = useState('')
  const [bgmSceneDescription, setBgmSceneDescription] = useState('')
  const [bgmPromptExtra, setBgmPromptExtra] = useState('')
  const [bgmCategoryId, setBgmCategoryId] = useState('suspense')
  const [bgmVersions, setBgmVersions] = useState(1)
  const [musicBrowseView, setMusicBrowseView] = useState<MusicBrowseView>('library')
  const [bgmLibraryFilter, setBgmLibraryFilter] = useState('all')
  const [bgmLibraryKeyword, setBgmLibraryKeyword] = useState('')
  const [dramas, setDramas] = useState<DramaProjectSummary[]>([])
  const [editingDramaId, setEditingDramaId] = useState<string | null>(null)
  const [editingDramaName, setEditingDramaName] = useState('')
  const [editingDramaDesc, setEditingDramaDesc] = useState('')
  const [selectedDrama, setSelectedDrama] = useState<DramaProject | null>(null)
  const [episodes, setEpisodes] = useState<DramaEpisodeSummary[]>([])
  const [selectedEpisode, setSelectedEpisode] = useState<DramaEpisode | null>(null)
  const [episode, setEpisode] = useState('E01')
  const [episodeName, setEpisodeName] = useState('')
  const [tagInput, setTagInput] = useState('romantic tension, ceo romance')
  const [scriptText, setScriptText] = useState(DEFAULT_SCRIPT)
  const [beats, setBeats] = useState<Beat[]>([])
  const [characters, setCharacters] = useState<CharacterRowState[]>([])
  const [job, setJob] = useState<JobSnapshot | null>(null)
  const [dramaBindings, setDramaBindings] = useState<DramaBinding[]>([])
  const [newDramaName, setNewDramaName] = useState('')
  const [newDramaDesc, setNewDramaDesc] = useState('')
  const [newEpisodeNo, setNewEpisodeNo] = useState('E01')
  const [newEpisodeName, setNewEpisodeName] = useState('')
  const [editingEpisodeId, setEditingEpisodeId] = useState<string | null>(null)
  const [editingEpisodeNo, setEditingEpisodeNo] = useState('')
  const [editingEpisodeName, setEditingEpisodeName] = useState('')
  const [voicePicker, setVoicePicker] = useState<VoicePickerState>(null)
  const [isJobDrawerOpen, setIsJobDrawerOpen] = useState(false)
  const [editorPanelHeight, setEditorPanelHeight] = useState<number | null>(null)
  const [sequenceState, setSequenceState] = useState<{ playing: boolean; currentIndex: number; total: number }>({
    playing: false,
    currentIndex: -1,
    total: 0,
  })
  const [loadingStage, setLoadingStage] = useState<
    | 'idle'
    | 'auth'
    | 'login'
    | 'logout'
    | 'loadUsers'
    | 'loadUsage'
    | 'createUser'
    | 'updateUser'
    | 'deleteUser'
    | 'parse'
    | 'generate'
    | 'retry'
    | 'saveConfig'
    | 'loadVoices'
    | 'preview'
    | 'loadBgm'
    | 'loadBgmLibrary'
    | 'downloadBgmLibrary'
    | 'createBgm'
    | 'openBgmJob'
    | 'createDrama'
    | 'updateDrama'
    | 'createEpisode'
    | 'updateEpisode'
    | 'openDrama'
    | 'openEpisode'
    | 'deleteDrama'
    | 'deleteEpisode'
  >('idle')
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  const isAdmin = currentUser?.role === 'admin'
  const parsedTags = useMemo(() => normalizeTags(tagInput), [tagInput])
  const providers = config?.providers ?? []
  const defaultProvider = providers.find((provider) => provider.is_default) ?? providers[0]
  const selectedBgmCategory = useMemo(
    () => bgmCategories.find((item) => item.id === bgmCategoryId) ?? bgmCategories[0] ?? null,
    [bgmCategories, bgmCategoryId],
  )
  const bgmLibraryCategoryCounts = useMemo(() => {
    const counts = new Map<string, number>()
    for (const item of bgmLibraryItems) {
      counts.set(item.category_id, (counts.get(item.category_id) ?? 0) + 1)
    }
    return counts
  }, [bgmLibraryItems])
  const filteredBgmLibraryItems = useMemo(() => {
    const keyword = bgmLibraryKeyword.trim().toLowerCase()
    return bgmLibraryItems.filter((item) => {
      if (bgmLibraryFilter !== 'all' && item.category_id !== bgmLibraryFilter) return false
      if (!keyword) return true
      const haystack = [item.title, item.job_title, item.category_label, item.scene_description, item.file_name]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
      return haystack.includes(keyword)
    })
  }, [bgmLibraryFilter, bgmLibraryItems, bgmLibraryKeyword])
  const bgmLibrarySections = useMemo(() => {
    const sectionMap = new Map<string, BgmLibraryItem[]>()
    for (const item of filteredBgmLibraryItems) {
      const bucket = sectionMap.get(item.category_id) ?? []
      bucket.push(item)
      sectionMap.set(item.category_id, bucket)
    }
    const sections = bgmCategories
      .filter((category) => sectionMap.has(category.id))
      .map((category) => ({
        id: category.id,
        label: category.label,
        items: sectionMap.get(category.id) ?? [],
      }))
    const uncategorized = [...sectionMap.entries()]
      .filter(([categoryId]) => !bgmCategories.some((item) => item.id === categoryId))
      .map(([categoryId, items]) => ({
        id: categoryId,
        label: items[0]?.category_label ?? '未分类',
        items,
    }))
    return [...sections, ...uncategorized]
  }, [bgmCategories, filteredBgmLibraryItems])
  const selectedBgmLibraryCategory = useMemo(
    () => bgmCategories.find((item) => item.id === bgmLibraryFilter) ?? null,
    [bgmCategories, bgmLibraryFilter],
  )
  const selectedBgmLibraryCategoryCount = useMemo(
    () => (bgmLibraryFilter === 'all' ? bgmLibraryItems.length : bgmLibraryCategoryCounts.get(bgmLibraryFilter) ?? 0),
    [bgmLibraryCategoryCounts, bgmLibraryFilter, bgmLibraryItems.length],
  )
  const voiceUsage = useMemo(() => buildVoiceUsage(characters), [characters])
  const duplicateVoiceEntries = useMemo(
    () => [...voiceUsage.entries()].filter(([, names]) => names.length > 1),
    [voiceUsage],
  )
  const completedAudioCount = useMemo(() => beats.filter((beat) => beat.output_url).length, [beats])
  const failedBeatCount = useMemo(() => beats.filter((beat) => beat.status === 'failed').length, [beats])
  const playableBeats = useMemo(
    () => [...beats].filter((beat) => beat.output_url).sort((a, b) => a.beat - b.beat),
    [beats],
  )
  const canPlayAll = playableBeats.length > 0 && playableBeats.length === beats.length
  const currentSequenceBeat = sequenceState.playing ? playableBeats[sequenceState.currentIndex]?.beat ?? null : null
  const pickerSlotPool = voicePicker && config ? config.voice_pools[voicePicker.slotId] : null
  const globalPreviewItem = useMemo<VoicePoolItem | null>(() => {
    if (!config) return null
    const firstPoolVoice = Object.values(config.voice_pools)
      .flatMap((pool) => pool.items)
      .find((item) => item.enabled && item.provider === 'volcengine')
    if (firstPoolVoice) {
      return {
        ...firstPoolVoice,
        speech_rate: config.defaults.speech_rate ?? null,
      }
    }
    const firstLibraryVoice = availableVoices.find((item) => item.provider === 'volcengine')
    if (!firstLibraryVoice) return null
    return {
      pool_item_id: `global_preview_${firstLibraryVoice.voice_id}`,
      provider: firstLibraryVoice.provider,
      voice_id: firstLibraryVoice.voice_id,
      voice_name: firstLibraryVoice.voice_name,
      resource_id: firstLibraryVoice.resource_id,
      speech_rate: config.defaults.speech_rate ?? null,
      volume: null,
      enabled: true,
      note: null,
    }
  }, [availableVoices, config])
  const globallyUsedPoolVoiceIds = useMemo(() => {
    if (!config) return new Set<string>()
    const used = new Set<string>()
    for (const pool of Object.values(config.voice_pools)) {
      for (const item of pool.items) {
        used.add(item.voice_id)
      }
    }
    return used
  }, [config])
  const pickerAvailableVoices = useMemo(() => {
    if (!voicePicker) return []
    const keyword = voicePicker.keyword.trim().toLowerCase()
    return availableVoices.filter((voice) => {
      if (globallyUsedPoolVoiceIds.has(voice.voice_id)) return false
      if (voicePicker.gender !== 'all' && voice.gender !== voicePicker.gender) return false
      if (!keyword) return true
      const haystack = [voice.voice_name, voice.voice_id, voice.gender, voice.age, voice.style, voice.category]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
      return haystack.includes(keyword)
    })
  }, [availableVoices, globallyUsedPoolVoiceIds, voicePicker])

  useEffect(() => {
    const handleAuthExpired = () => {
      stopAudioPlayback()
      setCurrentUser(null)
      setAuthChecked(true)
      setCurrentTab('workspace')
      setWorkspaceView('dramas')
      setSelectedDrama(null)
      setSelectedEpisode(null)
      setDramas([])
      setEpisodes([])
      setBgmJobs([])
      setBgmLibraryItems([])
      setSelectedBgmJob(null)
      setMusicBrowseView('library')
      setBgmLibraryFilter('all')
      setBgmLibraryKeyword('')
      setUsers([])
      setError('登录已失效，请重新登录')
    }

    window.addEventListener('tts-auth-expired', handleAuthExpired)
    void bootstrapAuth()
    return () => {
      window.removeEventListener('tts-auth-expired', handleAuthExpired)
    }
  }, [])

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause()
        audioRef.current.onended = null
        audioRef.current.onerror = null
      }
    }
  }, [])

  useEffect(() => {
    if (!isAdmin && currentTab !== 'workspace' && currentTab !== 'music') {
      setCurrentTab('workspace')
    }
  }, [currentTab, isAdmin])

  useEffect(() => {
    if (!successMessage) return
    const timer = window.setTimeout(() => setSuccessMessage(null), 2500)
    return () => window.clearTimeout(timer)
  }, [successMessage])

  useEffect(() => {
    if (currentTab === 'usage' && isAdmin) {
      void loadUsage()
    }
  }, [currentTab, isAdmin])

  useEffect(() => {
    if (currentTab === 'music' && currentUser) {
      void loadBgmJobs()
      void loadBgmLibrary()
    }
  }, [currentTab, currentUser?.id])

  useEffect(() => {
    if (currentTab !== 'workspace' || workspaceView !== 'editor') return
    const element = editorPanelRef.current
    if (!element) return

    const updateHeight = () => {
      const nextHeight = Math.round(element.getBoundingClientRect().height)
      setEditorPanelHeight((current) => (current === nextHeight ? current : nextHeight))
    }

    updateHeight()

    if (typeof ResizeObserver === 'undefined') {
      window.addEventListener('resize', updateHeight)
      return () => window.removeEventListener('resize', updateHeight)
    }

    const observer = new ResizeObserver(() => updateHeight())
    observer.observe(element)
    window.addEventListener('resize', updateHeight)
    return () => {
      observer.disconnect()
      window.removeEventListener('resize', updateHeight)
    }
  }, [currentTab, workspaceView])

  useEffect(() => {
    if (!authChecked || !currentUser) return
    void initialize()
  }, [authChecked, currentUser?.id, currentUser?.role])

  useEffect(() => {
    if (!job || job.status !== 'processing' || !selectedDrama || !selectedEpisode) return
    const timer = window.setInterval(() => {
      void request<JobSnapshot>(`/jobs/${job.job_id}`)
        .then((snapshot) => {
          setJob(snapshot)
          setBeats(snapshot.beats)
          setCharacters(toCharacterRows(snapshot.characters))
          setIsJobDrawerOpen(true)
          if (snapshot.status !== 'processing') {
            void refreshEpisode(selectedDrama.id, selectedEpisode.id)
            void loadDramaBindings(selectedDrama.id)
          }
        })
        .catch((err: Error) => setError(err.message))
    }, 1200)
    return () => window.clearInterval(timer)
  }, [job, selectedDrama, selectedEpisode])

  useEffect(() => {
    if (currentTab !== 'music' || !selectedBgmJob) return
    if (selectedBgmJob.status === 'succeeded' || selectedBgmJob.status === 'failed' || selectedBgmJob.status === 'timeouted' || selectedBgmJob.status === 'cancelled') {
      return
    }
    const timer = window.setInterval(() => {
      void request<BgmJob>(`/bgm/jobs/${selectedBgmJob.id}`)
        .then((payload) => {
          setSelectedBgmJob(payload)
          setBgmJobs((current) => current.map((item) => (item.id === payload.id ? payload : item)))
          if (payload.status === 'succeeded') {
            void refreshBgmLibrary()
          }
        })
        .catch((err: Error) => setError(err.message))
    }, 2500)
    return () => window.clearInterval(timer)
  }, [currentTab, selectedBgmJob])

  async function initialize() {
    try {
      const tasks: [
        Promise<VoiceSlot[]>,
        Promise<TtsConfig>,
        Promise<DramaProjectSummary[]>,
        Promise<BgmCategory[]>,
        Promise<BgmJob[]>,
        Promise<BgmLibraryItem[]>,
        Promise<AuthUser[]> | Promise<null>,
      ] = [
        request<VoiceSlot[]>('/voices'),
        request<TtsConfig>('/tts/config'),
        request<DramaProjectSummary[]>('/dramas'),
        request<BgmCategory[]>('/bgm/categories'),
        request<BgmJob[]>('/bgm/jobs'),
        request<BgmLibraryItem[]>('/bgm/library'),
        isAdmin ? request<AuthUser[]>('/users') : Promise.resolve(null),
      ]
      const [slotItems, configPayload, dramaList, bgmCategoryList, bgmJobList, bgmLibraryList, userList] = await Promise.all(tasks)
      setVoiceSlots(slotItems)
      setConfig(configPayload)
      setDramas(dramaList)
      setBgmCategories(bgmCategoryList)
      setBgmJobs(bgmJobList)
      setBgmLibraryItems(bgmLibraryList)
      setSelectedBgmJob((current) => {
        if (!current) return bgmJobList[0] ?? null
        return bgmJobList.find((item) => item.id === current.id) ?? bgmJobList[0] ?? null
      })
      if (bgmCategoryList.length > 0) {
        setBgmCategoryId((current) => (bgmCategoryList.some((item) => item.id === current) ? current : bgmCategoryList[0].id))
      }
      setUsers(userList ?? [])
      const provider = configPayload.providers.find((item) => item.is_default) ?? configPayload.providers[0]
      if (isAdmin && provider?.supports_voice_listing) {
        const voices = await request<VoiceLibraryItem[]>(`/tts/providers/${provider.id}/voices?english_only=true`)
        setAvailableVoices(voices)
      } else {
        setAvailableVoices([])
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '初始化失败')
    }
  }

  async function bootstrapAuth() {
    setLoadingStage('auth')
    setError(null)
    try {
      if (!authToken) {
        setAuthChecked(true)
        return
      }
      const user = await request<AuthUser>('/auth/me')
      setCurrentUser(user)
      setAuthChecked(true)
    } catch (err) {
      setAuthToken(null)
      setCurrentUser(null)
      setAuthChecked(true)
      setError(err instanceof Error ? err.message : '登录状态校验失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function loadUsers() {
    if (!isAdmin) return
    setLoadingStage('loadUsers')
    setError(null)
    try {
      const payload = await request<AuthUser[]>('/users')
      setUsers(payload)
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载账号失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function loadUsage() {
    if (!isAdmin) return
    setLoadingStage('loadUsage')
    setError(null)
    try {
      const query = new URLSearchParams()
      if (usageStartDate) query.set('start_date', usageStartDate)
      if (usageEndDate) query.set('end_date', usageEndDate)
      const payload = await request<UsageSummaryResponse>(`/usage/tts?${query.toString()}`)
      setUsageSummary(payload)
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载用量统计失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function loadBgmJobs() {
    setLoadingStage('loadBgm')
    setError(null)
    try {
      const payload = await request<BgmJob[]>('/bgm/jobs')
      setBgmJobs(payload)
      setSelectedBgmJob((current) => {
        if (!payload.length) return null
        if (!current) return payload[0]
        return payload.find((item) => item.id === current.id) ?? payload[0]
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载音乐任务失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function loadBgmLibrary() {
    setLoadingStage('loadBgmLibrary')
    setError(null)
    try {
      const payload = await request<BgmLibraryItem[]>('/bgm/library')
      setBgmLibraryItems(payload)
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载音乐库失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function refreshBgmLibrary() {
    try {
      const payload = await request<BgmLibraryItem[]>('/bgm/library')
      setBgmLibraryItems(payload)
    } catch {
      // ignore background refresh failures
    }
  }

  async function handleDownloadBgmLibraryCategory() {
    if (bgmLibraryFilter === 'all' || !selectedBgmLibraryCategory) {
      setError('请先选择一个音乐分类后再批量下载')
      return
    }
    setLoadingStage('downloadBgmLibrary')
    setError(null)
    try {
      await downloadApiFile(
        `/bgm/library/download?category_id=${encodeURIComponent(selectedBgmLibraryCategory.id)}`,
        `bgm_library_${selectedBgmLibraryCategory.id}.zip`,
      )
      setSuccessMessage(`已开始下载 ${selectedBgmLibraryCategory.label} 分类音乐`)
    } catch (err) {
      setError(err instanceof Error ? err.message : '批量下载失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function openBgmJob(jobId: string) {
    setLoadingStage('openBgmJob')
    setError(null)
    try {
      const payload = await request<BgmJob>(`/bgm/jobs/${jobId}`)
      setMusicBrowseView('history')
      setSelectedBgmJob(payload)
      if (payload.status === 'succeeded') {
        void refreshBgmLibrary()
      }
      setBgmJobs((current) => {
        const exists = current.some((item) => item.id === payload.id)
        if (!exists) return [payload, ...current]
        return current.map((item) => (item.id === payload.id ? payload : item))
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : '打开音乐任务失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handleCreateBgm() {
    if (!selectedBgmCategory) {
      setError('请先选择音乐分类')
      return
    }
    setLoadingStage('createBgm')
    setError(null)
    setSuccessMessage(null)
    try {
      const payload = await request<BgmJob>('/bgm/jobs', {
        method: 'POST',
        body: JSON.stringify({
          title: bgmTitle,
          category_id: selectedBgmCategory.id,
          scene_description: bgmSceneDescription,
          prompt_extra: bgmPromptExtra,
          versions: bgmVersions,
        }),
      })
      setMusicBrowseView('history')
      setSelectedBgmJob(payload)
      setBgmJobs((current) => [payload, ...current.filter((item) => item.id !== payload.id)])
      setSuccessMessage('音乐任务已提交')
    } catch (err) {
      setError(err instanceof Error ? err.message : '创建音乐任务失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handleLogin() {
    if (!loginUsername.trim() || !loginPassword) {
      setError('请输入用户名和密码')
      return
    }
    setLoadingStage('login')
    setError(null)
    try {
      const payload = await request<LoginResponse>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          username: loginUsername,
          password: loginPassword,
        }),
      })
      setAuthToken(payload.token)
      setCurrentUser(payload.user)
      setCurrentTab('workspace')
      setWorkspaceView('dramas')
      setSelectedDrama(null)
      setSelectedEpisode(null)
      setEpisodes([])
      setBgmJobs([])
      setBgmLibraryItems([])
      setSelectedBgmJob(null)
      setMusicBrowseView('library')
      setBgmLibraryFilter('all')
      setBgmLibraryKeyword('')
      setBeats([])
      setCharacters([])
      setJob(null)
      setAuthChecked(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : '登录失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handleLogout() {
    setLoadingStage('logout')
    setError(null)
    try {
      await request<{ ok: boolean }>('/auth/logout', {
        method: 'POST',
      })
    } catch {
      // ignore logout errors and clear local state anyway
    } finally {
      stopAudioPlayback()
      setAuthToken(null)
      setCurrentUser(null)
      setCurrentTab('workspace')
      setWorkspaceView('dramas')
      setSelectedDrama(null)
      setSelectedEpisode(null)
      setDramas([])
      setBgmJobs([])
      setBgmLibraryItems([])
      setSelectedBgmJob(null)
      setMusicBrowseView('library')
      setBgmLibraryFilter('all')
      setBgmLibraryKeyword('')
      setEpisodes([])
      setUsers([])
      setBeats([])
      setCharacters([])
      setJob(null)
      setDramaBindings([])
      setLoadingStage('idle')
    }
  }

  async function handleCreateUser() {
    if (!newUsername.trim() || !newUserPassword.trim()) {
      setError('请填写用户名和密码')
      return
    }
    setLoadingStage('createUser')
    setError(null)
    try {
      await request<AuthUser>('/users', {
        method: 'POST',
        body: JSON.stringify({
          username: newUsername,
          password: newUserPassword,
          role: newUserRole,
          active: true,
        }),
      })
      setNewUsername('')
      setNewUserPassword('')
      setNewUserRole('user')
      await loadUsers()
    } catch (err) {
      setError(err instanceof Error ? err.message : '新建账号失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handleUpdateUser(userId: string, patch: { password?: string; role?: UserRole; active?: boolean }) {
    setLoadingStage('updateUser')
    setError(null)
    try {
      const payload = await request<AuthUser>(`/users/${userId}`, {
        method: 'PUT',
        body: JSON.stringify(patch),
      })
      setUsers((current) => current.map((item) => (item.id === userId ? payload : item)))
      if (currentUser?.id === userId) {
        setCurrentUser(payload)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '更新账号失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handleResetPassword(userId: string, username: string) {
    const password = window.prompt(`给账号 ${username} 设置新密码`, '')
    if (!password) return
    await handleUpdateUser(userId, { password })
  }

  async function handleDeleteUser(userId: string, username: string) {
    if (!window.confirm(`确认删除账号 ${username} 吗？`)) return
    setLoadingStage('deleteUser')
    setError(null)
    try {
      await request<{ ok: boolean }>(`/users/${userId}`, {
        method: 'DELETE',
      })
      setUsers((current) => current.filter((item) => item.id !== userId))
    } catch (err) {
      setError(err instanceof Error ? err.message : '删除账号失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function loadDramaBindings(dramaId: string) {
    const payload = await request<DramaBindingListResponse>(`/dramas/${dramaId}/bindings`)
    setDramaBindings(payload.bindings)
  }

  async function openDrama(dramaId: string) {
    setLoadingStage('openDrama')
    setError(null)
    try {
      const [drama, episodePayload] = await Promise.all([
        request<DramaProject>(`/dramas/${dramaId}`),
        request<DramaEpisodeListResponse>(`/dramas/${dramaId}/episodes`),
      ])
      setSelectedDrama(drama)
      setEpisodes(episodePayload.episodes)
      setSelectedEpisode(null)
      setWorkspaceView('episodes')
      setBeats([])
      setCharacters([])
      setJob(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : '打开剧目失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function refreshEpisodes(dramaId: string) {
    const payload = await request<DramaEpisodeListResponse>(`/dramas/${dramaId}/episodes`)
    setEpisodes(payload.episodes)
    setSelectedDrama(payload.drama)
  }

  function resetEditorState() {
    setScriptText(DEFAULT_SCRIPT)
    setTagInput('romantic tension, ceo romance')
    setBeats([])
    setCharacters([])
    setJob(null)
    setIsJobDrawerOpen(false)
    setSequenceState({ playing: false, currentIndex: -1, total: 0 })
  }

  async function createDrama() {
    if (!newDramaName.trim()) {
      setError('请先填写剧目名称')
      return
    }
    setLoadingStage('createDrama')
    setError(null)
    try {
      await request<DramaProject>('/dramas', {
        method: 'POST',
        body: JSON.stringify({
          name: newDramaName,
          description: newDramaDesc,
        }),
      })
      const dramaList = await request<DramaProjectSummary[]>('/dramas')
      setDramas(dramaList)
      setNewDramaName('')
      setNewDramaDesc('')
    } catch (err) {
      setError(err instanceof Error ? err.message : '新建剧目失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  function startEditDrama(drama: DramaProjectSummary) {
    setEditingDramaId(drama.id)
    setEditingDramaName(drama.name)
    setEditingDramaDesc(drama.description ?? '')
    setError(null)
  }

  function cancelEditDrama() {
    setEditingDramaId(null)
    setEditingDramaName('')
    setEditingDramaDesc('')
  }

  async function updateDrama(dramaId: string) {
    if (!editingDramaName.trim()) {
      setError('请先填写剧目名称')
      return
    }
    setLoadingStage('updateDrama')
    setError(null)
    try {
      const payload = await request<DramaProject>(`/dramas/${dramaId}`, {
        method: 'PUT',
        body: JSON.stringify({
          name: editingDramaName,
          description: editingDramaDesc,
        } satisfies DramaProjectUpdateRequest),
      })
      setDramas((current) =>
        current.map((item) =>
          item.id === dramaId
            ? {
                ...item,
                name: payload.name,
                description: payload.description,
                updated_at: payload.updated_at,
              }
            : item,
        ),
      )
      if (selectedDrama?.id === dramaId) {
        setSelectedDrama(payload)
      }
      cancelEditDrama()
      setSuccessMessage('剧目已更新')
    } catch (err) {
      setError(err instanceof Error ? err.message : '更新剧目失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function deleteDrama(dramaId: string) {
    if (!window.confirm('确认删除这个剧目吗？删除后该剧目的剧集也会一起消失。')) return
    setLoadingStage('deleteDrama')
    setError(null)
    try {
      await request<{ ok: boolean }>(`/dramas/${dramaId}`, {
        method: 'DELETE',
      })
      const dramaList = await request<DramaProjectSummary[]>('/dramas')
      setDramas(dramaList)
      if (selectedDrama?.id === dramaId) {
        setSelectedDrama(null)
        setSelectedEpisode(null)
        setEpisodes([])
        setWorkspaceView('dramas')
        setBeats([])
        setCharacters([])
        setJob(null)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '删除剧目失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function createEpisode() {
    if (!selectedDrama) {
      setError('请先进入一个剧目')
      return
    }
    if (!newEpisodeNo.trim()) {
      setError('请先填写剧集编号')
      return
    }
    setLoadingStage('createEpisode')
    setError(null)
    try {
      const created = await request<DramaEpisode>(`/dramas/${selectedDrama.id}/episodes`, {
        method: 'POST',
        body: JSON.stringify({
          episode: newEpisodeNo,
          name: newEpisodeName,
        }),
      })
      await refreshEpisodes(selectedDrama.id)
      await openEpisode(selectedDrama.id, created.id)
      setNewEpisodeNo('E01')
      setNewEpisodeName('')
    } catch (err) {
      setError(err instanceof Error ? err.message : '新建剧集失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  function startEditEpisode(item: DramaEpisodeSummary) {
    setEditingEpisodeId(item.id)
    setEditingEpisodeNo(item.episode)
    setEditingEpisodeName(item.name ?? '')
    setError(null)
  }

  function cancelEditEpisode() {
    setEditingEpisodeId(null)
    setEditingEpisodeNo('')
    setEditingEpisodeName('')
  }

  async function updateEpisode(dramaId: string, episodeId: string) {
    if (!editingEpisodeNo.trim()) {
      setError('请先填写剧集编号')
      return
    }
    setLoadingStage('updateEpisode')
    setError(null)
    try {
      const payload = await request<DramaEpisode>(`/dramas/${dramaId}/episodes/${episodeId}`, {
        method: 'PUT',
        body: JSON.stringify({
          episode: editingEpisodeNo,
          name: editingEpisodeName,
        }),
      })
      setEpisodes((current) =>
        current.map((item) =>
          item.id === episodeId
            ? {
                ...item,
                episode: payload.episode,
                name: payload.name,
                updated_at: payload.updated_at,
              }
            : item,
        ),
      )
      if (selectedEpisode?.id === episodeId) {
        setSelectedEpisode(payload)
        setEpisode(payload.episode)
        setEpisodeName(payload.name ?? '')
      }
      cancelEditEpisode()
      setSuccessMessage('剧集已更新')
    } catch (err) {
      setError(err instanceof Error ? err.message : '更新剧集失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function deleteEpisode(dramaId: string, episodeId: string) {
    if (!window.confirm('确认删除这个剧集吗？')) return
    setLoadingStage('deleteEpisode')
    setError(null)
    try {
      await request<{ ok: boolean }>(`/dramas/${dramaId}/episodes/${episodeId}`, {
        method: 'DELETE',
      })
      await refreshEpisodes(dramaId)
      if (selectedEpisode?.id === episodeId) {
        setSelectedEpisode(null)
        setWorkspaceView('episodes')
        setBeats([])
        setCharacters([])
        setJob(null)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '删除剧集失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function refreshEpisode(dramaId: string, episodeId: string) {
    const payload = await request<DramaEpisode>(`/dramas/${dramaId}/episodes/${episodeId}`)
    setSelectedEpisode(payload)
    setEpisode(payload.episode)
    setEpisodeName(payload.name ?? '')
    setScriptText(payload.script_text ?? '')
    setTagInput((payload.content_tags ?? []).join(', '))
    if (payload.last_job) {
      const resolvedCharacters = resolvePoolPreviewSelections(toCharacterRows(payload.last_job.characters), config)
      setCharacters(resolvedCharacters)
      setBeats(applyBeatVoicePreview(payload.last_job.beats, resolvedCharacters))
    } else if (payload.last_parse) {
      const resolvedCharacters = resolvePoolPreviewSelections(toCharacterRows(payload.last_parse.characters), config)
      setCharacters(resolvedCharacters)
      setBeats(applyBeatVoicePreview(payload.last_parse.beats, resolvedCharacters))
    } else {
      setCharacters([])
      setBeats([])
    }
    setJob(payload.last_job ?? null)
  }

  async function openEpisode(dramaId: string, episodeId: string) {
    setLoadingStage('openEpisode')
    setError(null)
    try {
      await Promise.all([refreshEpisode(dramaId, episodeId), loadDramaBindings(dramaId)])
      setWorkspaceView('editor')
    } catch (err) {
      setError(err instanceof Error ? err.message : '打开剧集失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function persistEpisodeDraft(nextPatch?: { episode?: string; name?: string; scriptText?: string; contentTags?: string[] }) {
    if (!selectedDrama || !selectedEpisode) return
    await request<DramaEpisode>(`/dramas/${selectedDrama.id}/episodes/${selectedEpisode.id}`, {
      method: 'PUT',
      body: JSON.stringify({
        episode: nextPatch?.episode ?? episode,
        name: nextPatch?.name ?? episodeName,
        script_text: nextPatch?.scriptText ?? scriptText,
        content_tags: nextPatch?.contentTags ?? parsedTags,
      }),
    })
    await refreshEpisodes(selectedDrama.id)
  }

  async function handleParse() {
    if (!selectedDrama || !selectedEpisode) {
      setError('请先进入一个剧集')
      return
    }
    setLoadingStage('parse')
    setError(null)
    try {
      const payload = await request<ParseResponse>('/parse', {
        method: 'POST',
        body: JSON.stringify({
          episode,
          episode_id: selectedEpisode.id,
          script_text: scriptText,
          content_tags: parsedTags,
          drama_id: selectedDrama.id,
        }),
      })
      const resolvedCharacters = resolvePoolPreviewSelections(toCharacterRows(payload.characters), config)
      setCharacters(resolvedCharacters)
      setBeats(applyBeatVoicePreview(payload.beats, resolvedCharacters))
      setJob(null)
      setIsJobDrawerOpen(false)
      setSequenceState({ playing: false, currentIndex: -1, total: 0 })
      await refreshEpisodes(selectedDrama.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : '解析失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  function updateCharacterVoice(name: string, voiceId: string) {
    if (!config) return
    setCharacters((current) => {
      const nextCharacters = current.map((character) => {
        if (character.name !== name) return character
        const items = poolItemsForCharacter(character, config)
        const match = items.find((item) => item.voice_id === voiceId)
        return {
          ...character,
          voiceId,
          effectiveVoiceId: voiceId,
          voiceName: match?.voice_name ?? '',
          provider: match?.provider ?? character.provider,
        }
      })
      const resolvedCharacters = resolvePoolPreviewSelections(nextCharacters, config)
      setBeats((currentBeats) => applyBeatVoicePreview(currentBeats, resolvedCharacters))
      return resolvedCharacters
    })
  }

  function updateProvider(providerId: string, patch: Partial<TtsProviderConfig>) {
    if (!config) return
    const nextProviders = config.providers.map((provider) => {
      if (provider.id !== providerId) {
        return patch.is_default ? { ...provider, is_default: false } : provider
      }
      return { ...provider, ...patch }
    })
    void persistConfig({ ...config, providers: nextProviders })
  }

  function updateDefaults(patch: Partial<TtsConfig['defaults']>) {
    if (!config) return
    void persistConfig({
      ...config,
      defaults: {
        ...config.defaults,
        ...patch,
      },
    })
  }

  function addVoiceToPool(slotId: string, voice: VoiceLibraryItem | null) {
    if (!config || !voice) return
    const pool = config.voice_pools[slotId]
    if (!pool) return
    const exists = pool.items.some((item) => item.voice_id === voice.voice_id)
    if (exists) return
    void persistConfig({
      ...config,
      voice_pools: {
        ...config.voice_pools,
        [slotId]: {
          ...pool,
          items: [
            ...pool.items,
            {
              pool_item_id: `${slotId}_${Date.now()}`,
              provider: voice.provider,
              voice_id: voice.voice_id,
              voice_name: voice.voice_name,
              resource_id: voice.resource_id,
              speech_rate: null,
              volume: null,
              enabled: true,
              note: null,
            },
          ],
        },
      },
    })
  }

  function addVoicesToPool(slotId: string, voices: VoiceLibraryItem[]) {
    if (!config || voices.length === 0) return
    const pool = config.voice_pools[slotId]
    if (!pool) return

    const existingIds = new Set(pool.items.map((item) => item.voice_id))
    const newItems = voices
      .filter((voice) => !existingIds.has(voice.voice_id))
      .map((voice, index) => ({
        pool_item_id: `${slotId}_${Date.now()}_${index}`,
        provider: voice.provider,
        voice_id: voice.voice_id,
        voice_name: voice.voice_name,
        resource_id: voice.resource_id,
        speech_rate: null,
        volume: null,
        enabled: true,
        note: null,
      }))

    if (newItems.length === 0) return

    void persistConfig({
      ...config,
      voice_pools: {
        ...config.voice_pools,
        [slotId]: {
          ...pool,
          items: [...pool.items, ...newItems],
        },
      },
    })
  }

  function openVoicePicker(slotId: string) {
    setVoicePicker({
      slotId,
      selectedVoiceIds: [],
      keyword: '',
      gender: 'all',
    })
  }

  function closeVoicePicker() {
    setVoicePicker(null)
  }

  function toggleVoicePickerSelection(voiceId: string) {
    setVoicePicker((current) => {
      if (!current) return current
      const selected = current.selectedVoiceIds.includes(voiceId)
        ? current.selectedVoiceIds.filter((item) => item !== voiceId)
        : [...current.selectedVoiceIds, voiceId]
      return { ...current, selectedVoiceIds: selected }
    })
  }

  function setVoicePickerKeyword(keyword: string) {
    setVoicePicker((current) => (current ? { ...current, keyword } : current))
  }

  function setVoicePickerGender(gender: 'all' | 'male' | 'female') {
    setVoicePicker((current) => (current ? { ...current, gender } : current))
  }

  function addSelectedVoicesToPool() {
    if (!voicePicker) return
    const targetVoices = availableVoices.filter((voice) => voicePicker.selectedVoiceIds.includes(voice.voice_id))
    addVoicesToPool(voicePicker.slotId, targetVoices)
    closeVoicePicker()
  }

  function updatePoolItem(slotId: string, poolItemId: string, patch: Partial<VoicePoolItem>) {
    if (!config) return
    const pool = config.voice_pools[slotId]
    if (!pool) return
    void persistConfig({
      ...config,
      voice_pools: {
        ...config.voice_pools,
        [slotId]: {
          ...pool,
          items: pool.items.map((item) => (item.pool_item_id === poolItemId ? { ...item, ...patch } : item)),
        },
      },
    })
  }

  function removePoolItem(slotId: string, poolItemId: string) {
    if (!config) return
    const pool = config.voice_pools[slotId]
    if (!pool) return
    void persistConfig({
      ...config,
      voice_pools: {
        ...config.voice_pools,
        [slotId]: {
          ...pool,
          items: pool.items.filter((item) => item.pool_item_id !== poolItemId),
        },
      },
    })
  }

  async function handleReloadVoices() {
    if (!defaultProvider) return
    setLoadingStage('loadVoices')
    setError(null)
    try {
      const voices = await request<VoiceLibraryItem[]>(`/tts/providers/${defaultProvider.id}/voices?english_only=true`)
      setAvailableVoices(voices)
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载音色失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handleSaveConfig() {
    if (!config) return
    setLoadingStage('saveConfig')
    setError(null)
    setSuccessMessage(null)
    try {
      const payload = await request<TtsConfig>('/tts/config', {
        method: 'PUT',
        body: JSON.stringify(config),
      })
      setConfig(payload)
      setSuccessMessage('配置已保存成功')
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存配置失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function persistConfig(nextConfig: TtsConfig) {
    setConfig(nextConfig)
    setLoadingStage('saveConfig')
    setError(null)
    try {
      const payload = await request<TtsConfig>('/tts/config', {
        method: 'PUT',
        body: JSON.stringify(nextConfig),
      })
      setConfig(payload)
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存配置失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  function stopAudioPlayback() {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      audioRef.current.onended = null
      audioRef.current.onerror = null
    }
    audioRef.current = null
    setSequenceState({ playing: false, currentIndex: -1, total: 0 })
  }

  async function handlePreviewVoice(item: VoicePoolItem) {
    setLoadingStage('preview')
    setError(null)
    try {
      stopAudioPlayback()
      const payload = await request<{ preview_url: string }>('/tts/preview', {
        method: 'POST',
        body: JSON.stringify({
          provider: item.provider,
          voice_id: item.voice_id,
          voice_name: item.voice_name,
          resource_id: item.resource_id,
          speech_rate: item.speech_rate,
          volume: item.volume,
        }),
      })
      const audio = new Audio(payload.preview_url)
      audio.onended = () => {
        audioRef.current = null
      }
      audio.onerror = () => {
        audioRef.current = null
      }
      audioRef.current = audio
      void audio.play()
    } catch (err) {
      setError(err instanceof Error ? err.message : '试听失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handlePreviewCharacterVoice(character: CharacterRowState) {
    if (!config) return
    const item = poolItemsForCharacter(character, config).find((entry) => entry.voice_id === character.voiceId)
    if (!item) return
    await handlePreviewVoice(item)
  }

  async function handlePreviewGlobalSpeechRate() {
    if (!globalPreviewItem) {
      setError('当前没有可用于试听的豆包音色，请先刷新豆包音色或在音色池中加入一个豆包音色')
      return
    }
    await handlePreviewVoice(globalPreviewItem)
  }

  async function handlePreviewBeat(beat: Beat) {
    if (!beat.output_url) {
      setError(`B${String(beat.beat).padStart(2, '0')} 还没有生成音频`)
      return
    }
    stopAudioPlayback()
    setError(null)
    const audio = new Audio(beat.output_url)
    audioRef.current = audio
    audio.onended = () => {
      audioRef.current = null
    }
    audio.onerror = () => {
      audioRef.current = null
      setError(`B${String(beat.beat).padStart(2, '0')} 播放失败`)
    }
    try {
      await audio.play()
    } catch (err) {
      audioRef.current = null
      setError(err instanceof Error ? err.message : '单条试听失败')
    }
  }

  async function playBeatSequence(list: Beat[], index: number) {
    if (index >= list.length) {
      stopAudioPlayback()
      return
    }
    const beat = list[index]
    if (!beat.output_url) {
      stopAudioPlayback()
      setError(`B${String(beat.beat).padStart(2, '0')} 没有可播放音频`)
      return
    }
    const audio = new Audio(beat.output_url)
    audioRef.current = audio
    setSequenceState({
      playing: true,
      currentIndex: index,
      total: list.length,
    })
    audio.onended = () => {
      void playBeatSequence(list, index + 1)
    }
    audio.onerror = () => {
      stopAudioPlayback()
      setError(`B${String(beat.beat).padStart(2, '0')} 播放失败`)
    }
    try {
      await audio.play()
    } catch (err) {
      stopAudioPlayback()
      setError(err instanceof Error ? err.message : '整集试听失败')
    }
  }

  async function handlePlayAll() {
    if (sequenceState.playing) {
      stopAudioPlayback()
      return
    }
    if (!canPlayAll) {
      setError('请先完成生成，再整集顺序试听')
      return
    }
    setError(null)
    stopAudioPlayback()
    await playBeatSequence(playableBeats, 0)
  }

  async function handleGenerate() {
    if (!selectedDrama || !selectedEpisode) {
      setError('请先进入一个剧集')
      return
    }
    setLoadingStage('generate')
    setError(null)
    try {
      const overrides = Object.fromEntries(
        characters
          .filter(
            (character) =>
              character.effectiveVoiceId !== character.initialVoiceId ||
              character.provider !== character.initialProvider ||
              character.locked !== character.initialLocked,
          )
          .map((character) => [
            character.name,
            {
              slot_id: character.slotId,
              provider: character.provider,
              voice_id: character.effectiveVoiceId,
              voice_name: character.voiceName,
              locked: true,
            },
          ]),
      )
      const snapshot = await request<JobSnapshot>('/generate', {
        method: 'POST',
        body: JSON.stringify({
          drama_id: selectedDrama.id,
          episode_id: selectedEpisode.id,
          episode,
          script_text: scriptText,
          content_tags: parsedTags,
          overrides,
          normalize_audio: true,
          trim_silence: true,
        }),
      })
      setJob(snapshot)
      setBeats(snapshot.beats)
      setCharacters(toCharacterRows(snapshot.characters))
      setIsJobDrawerOpen(true)
      await refreshEpisode(selectedDrama.id, selectedEpisode.id)
      await refreshEpisodes(selectedDrama.id)
      await loadDramaBindings(selectedDrama.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : '生成失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  async function handleRetryBeat(beatNumber: number) {
    if (!job || !selectedDrama || !selectedEpisode) return
    setLoadingStage('retry')
    setError(null)
    try {
      const snapshot = await request<JobSnapshot>(`/jobs/${job.job_id}/retry`, {
        method: 'POST',
        body: JSON.stringify({ beat: beatNumber }),
      })
      setJob(snapshot)
      setBeats(snapshot.beats)
      setCharacters(toCharacterRows(snapshot.characters))
      setIsJobDrawerOpen(true)
      await refreshEpisode(selectedDrama.id, selectedEpisode.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : '重试失败')
    } finally {
      setLoadingStage('idle')
    }
  }

  const pageTitle =
    workspaceView === 'dramas'
      ? '剧目任务'
      : workspaceView === 'episodes'
        ? `${selectedDrama?.name ?? '剧目'} · 剧集列表`
        : `${selectedDrama?.name ?? '剧目'} / ${episode} ${episodeName ? `· ${episodeName}` : ''}`

  const headerFacts =
    currentTab === 'config'
      ? [
          { label: '默认服务商', value: defaultProvider?.label ?? '未设置' },
          { label: '英文音色库', value: `${availableVoices.length} 个` },
          { label: '槽位规则', value: `${voiceSlots.length} 个抽象音色槽` },
        ]
      : currentTab === 'music'
        ? [
            { label: '音乐分类', value: `${bgmCategories.length} 类` },
            { label: '音乐库', value: `${bgmLibraryItems.length} 首` },
            {
              label: '当前状态',
              value: selectedBgmJob ? `${formatMusicStatus(selectedBgmJob.status)} · ${selectedBgmJob.choices.length} 首` : `${bgmJobs.length} 条生成记录`,
            },
          ]
      : currentTab === 'users'
        ? [
            { label: '当前账号', value: currentUser?.username ?? '未登录' },
            { label: '账号总数', value: `${users.length} 个` },
            { label: '权限范围', value: '超级管理员可管理全部账号' },
          ]
      : currentTab === 'usage'
        ? [
            { label: '统计区间', value: `${usageStartDate || '不限'} ~ ${usageEndDate || '不限'}` },
            { label: '总字符数', value: `${usageSummary?.total_characters ?? 0}` },
            { label: '总费用', value: formatCost(usageSummary?.total_cost ?? 0) },
          ]
      : workspaceView === 'dramas'
        ? [
            { label: '当前步骤', value: '1 / 3 选择剧目' },
            { label: '剧目总数', value: `${dramas.length} 个` },
            { label: '当前账号', value: currentUser?.username ?? '未登录' },
          ]
        : workspaceView === 'episodes'
          ? [
              { label: '当前步骤', value: '2 / 3 选择剧集' },
              { label: '当前剧目', value: selectedDrama?.name ?? '未选择' },
              { label: '剧集数量', value: `${episodes.length} 集` },
            ]
          : [
              { label: '当前步骤', value: '3 / 3 剧集编辑' },
              { label: '自动保存', value: '编号、标签、脚本失焦即保存' },
              { label: '当前状态', value: job ? `${job.status} · ${job.completed}/${job.total}` : `${beats.length} Beat / ${characters.length} 角色` },
            ]

  if (!authChecked || loadingStage === 'auth') {
    return (
      <div className="auth-shell">
        <section className="auth-card panel">
          <div className="auth-header">
            <h2>登录</h2>
          </div>
          <div className="placeholder-card compact">正在加载...</div>
        </section>
      </div>
    )
  }

  if (!currentUser) {
    return (
      <div className="auth-shell">
        <section className="auth-card panel">
          <div className="auth-header">
            <h2>登录</h2>
            <p>请输入账号和密码</p>
          </div>

          {error ? (
            <div className="banner error">
              <CircleAlert size={16} />
              <span>{error}</span>
            </div>
          ) : null}

          <div className="auth-form-grid">
            <label className="field">
              <span>用户名</span>
              <input value={loginUsername} onChange={(event) => setLoginUsername(event.target.value)} placeholder="请输入用户名" />
            </label>
            <label className="field">
              <span>密码</span>
              <input
                type="password"
                value={loginPassword}
                onChange={(event) => setLoginPassword(event.target.value)}
                placeholder="请输入密码"
                onKeyDown={(event) => {
                  if (event.key === 'Enter') {
                    void handleLogin()
                  }
                }}
              />
            </label>
          </div>

          <div className="action-row">
            <button className="button primary" onClick={() => void handleLogin()} disabled={loadingStage === 'login'}>
              {loadingStage === 'login' ? <LoaderCircle className="spin" size={16} /> : <ShieldCheck size={16} />}
              登录
            </button>
          </div>
        </section>
      </div>
    )
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-main">
          <p className="eyebrow">短剧音频工作台</p>
          <h1>
            {currentTab === 'workspace'
              ? pageTitle
              : currentTab === 'music'
                ? 'AI 背景音乐'
                : currentTab === 'config'
                ? '配音配置'
                : currentTab === 'users'
                  ? '账号管理'
                  : 'TTS 用量统计'}
          </h1>
          <div className="topbar-facts">
            {headerFacts.map((item) => (
              <div className="topbar-fact" key={item.label}>
                <span>{item.label}</span>
                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
        </div>
        <div className="header-side tabs">
          <button className={`tab-button ${currentTab === 'workspace' ? 'active' : ''}`} onClick={() => setCurrentTab('workspace')}>
            <FolderKanban size={16} />
            任务管理
          </button>
          <button className={`tab-button ${currentTab === 'music' ? 'active' : ''}`} onClick={() => setCurrentTab('music')}>
            <Sparkles size={16} />
            AI音乐
          </button>
          {isAdmin ? (
            <button className={`tab-button ${currentTab === 'config' ? 'active' : ''}`} onClick={() => setCurrentTab('config')}>
              <Settings2 size={16} />
              配音配置
            </button>
          ) : null}
          {isAdmin ? (
            <button className={`tab-button ${currentTab === 'users' ? 'active' : ''}`} onClick={() => setCurrentTab('users')}>
              <UserCog size={16} />
              账号管理
            </button>
          ) : null}
          {isAdmin ? (
            <button className={`tab-button ${currentTab === 'usage' ? 'active' : ''}`} onClick={() => setCurrentTab('usage')}>
              <BarChart3 size={16} />
              用量统计
            </button>
          ) : null}
          <div className="user-badge">
            <Users size={15} />
            <span>{currentUser.username}</span>
            <strong>{currentUser.role === 'admin' ? '超级管理员' : '用户'}</strong>
          </div>
          <button className="tab-button" onClick={() => void handleLogout()} disabled={loadingStage === 'logout'}>
            {loadingStage === 'logout' ? <LoaderCircle className="spin" size={16} /> : <LogOut size={16} />}
            退出登录
          </button>
        </div>
      </header>

      {error ? (
        <div className="banner error sticky-banner">
          <CircleAlert size={16} />
          <span>{error}</span>
        </div>
      ) : null}

      {successMessage ? (
        <div className="banner success sticky-banner">
          <ShieldCheck size={16} />
          <span>{successMessage}</span>
        </div>
      ) : null}

      {currentTab === 'workspace' ? (
        <>
          {workspaceView === 'dramas' ? (
            <main className="workspace single-column">
              <section className="panel editor-panel">
                <div className="panel-head">
                  <div>
                    <p className="panel-kicker">第一步</p>
                    <h2>剧目任务列表</h2>
                  </div>
                  <div className="status-pill idle">
                    <FolderKanban size={14} />
                    <span>{dramas.length} 个剧目</span>
                  </div>
                </div>

                <div className="task-create-grid">
                  <label className="field">
                    <span>剧目名称</span>
                    <input value={newDramaName} onChange={(event) => setNewDramaName(event.target.value)} placeholder="例如：霸总错爱" />
                  </label>
                  <label className="field">
                    <span>备注</span>
                    <input value={newDramaDesc} onChange={(event) => setNewDramaDesc(event.target.value)} placeholder="可选" />
                  </label>
                  <button className="button primary align-end" onClick={createDrama} disabled={loadingStage !== 'idle' && loadingStage !== 'createDrama'}>
                    {loadingStage === 'createDrama' ? <LoaderCircle className="spin" size={16} /> : <Plus size={16} />}
                    新建剧目
                  </button>
                </div>

                <div className="card-list top-gap">
                  {dramas.length === 0 ? (
                    <div className="placeholder-card">还没有剧目，先新建一个。</div>
                  ) : (
                    dramas.map((drama) => (
                      <article className="list-card" key={drama.id}>
                        <div>
                          {editingDramaId === drama.id ? (
                            <div className="task-create-grid">
                              <label className="field">
                                <span>剧目名称</span>
                                <input value={editingDramaName} onChange={(event) => setEditingDramaName(event.target.value)} />
                              </label>
                              <label className="field">
                                <span>备注</span>
                                <input value={editingDramaDesc} onChange={(event) => setEditingDramaDesc(event.target.value)} placeholder="可选" />
                              </label>
                            </div>
                          ) : (
                            <>
                              <div className="card-title-row">
                                <strong>{drama.name}</strong>
                                <span className="mini-status idle">{drama.id}</span>
                              </div>
                              <p className="card-meta">{drama.description || '无备注'}</p>
                            </>
                          )}
                          <div className="beat-meta">
                            <span>剧集数: {drama.episode_count}</span>
                            <span>角色绑定: {drama.character_count}</span>
                            {isAdmin ? <span>创建人: {drama.owner_username ?? '未记录'}</span> : null}
                          </div>
                        </div>
                        <div className="row-actions">
                          {editingDramaId === drama.id ? (
                            <>
                              <button className="button secondary" onClick={cancelEditDrama} disabled={loadingStage !== 'idle' && loadingStage !== 'updateDrama'}>
                                <X size={16} />
                                取消
                              </button>
                              <button className="button primary" onClick={() => void updateDrama(drama.id)} disabled={loadingStage !== 'idle' && loadingStage !== 'updateDrama'}>
                                {loadingStage === 'updateDrama' ? <LoaderCircle className="spin" size={16} /> : <ShieldCheck size={16} />}
                                保存
                              </button>
                            </>
                          ) : (
                            <>
                              <button className="button secondary" onClick={() => startEditDrama(drama)} disabled={loadingStage !== 'idle' && loadingStage !== 'updateDrama'}>
                                <Pencil size={16} />
                                改剧名
                              </button>
                              <button className="button secondary" onClick={() => void openDrama(drama.id)} disabled={loadingStage !== 'idle' && loadingStage !== 'openDrama'}>
                                {loadingStage === 'openDrama' ? <LoaderCircle className="spin" size={16} /> : <FolderKanban size={16} />}
                                进入
                              </button>
                            </>
                          )}
                          <button className="button danger" onClick={() => void deleteDrama(drama.id)} disabled={loadingStage !== 'idle' && loadingStage !== 'deleteDrama'}>
                            {loadingStage === 'deleteDrama' ? <LoaderCircle className="spin" size={16} /> : <Trash2 size={16} />}
                            删除
                          </button>
                        </div>
                      </article>
                    ))
                  )}
                </div>
              </section>
            </main>
          ) : null}

          {workspaceView === 'episodes' && selectedDrama ? (
            <main className="workspace single-column">
              <section className="panel editor-panel">
                <div className="panel-head">
                  <div>
                    <p className="panel-kicker">第二步</p>
                    <h2>{selectedDrama.name} · 剧集列表</h2>
                  </div>
                  <button className="button secondary" onClick={() => setWorkspaceView('dramas')}>
                    <ArrowLeft size={16} />
                    返回剧目列表
                  </button>
                </div>

                <div className="task-create-grid">
                  <label className="field compact">
                    <span>剧集编号</span>
                    <input value={newEpisodeNo} onChange={(event) => setNewEpisodeNo(event.target.value.toUpperCase())} placeholder="E01" />
                  </label>
                  <label className="field">
                    <span>剧集名称</span>
                    <input value={newEpisodeName} onChange={(event) => setNewEpisodeName(event.target.value)} placeholder="可选，例如：初遇" />
                  </label>
                  <button className="button primary align-end" onClick={createEpisode} disabled={loadingStage !== 'idle' && loadingStage !== 'createEpisode'}>
                    {loadingStage === 'createEpisode' ? <LoaderCircle className="spin" size={16} /> : <Plus size={16} />}
                    新建剧集
                  </button>
                </div>

                <div className="card-list top-gap">
                  {episodes.length === 0 ? (
                    <div className="placeholder-card">这个剧目还没有剧集。</div>
                  ) : (
                    episodes.map((item) => (
                      <article className="list-card" key={item.id}>
                        <div>
                          {editingEpisodeId === item.id ? (
                            <div className="task-create-grid">
                              <label className="field compact">
                                <span>剧集编号</span>
                                <input value={editingEpisodeNo} onChange={(event) => setEditingEpisodeNo(event.target.value.toUpperCase())} />
                              </label>
                              <label className="field">
                                <span>剧集名称</span>
                                <input value={editingEpisodeName} onChange={(event) => setEditingEpisodeName(event.target.value)} placeholder="可选，例如：初遇" />
                              </label>
                            </div>
                          ) : (
                            <div className="card-title-row">
                              <strong>{item.episode}</strong>
                              {item.name ? <span className="mini-status idle">{item.name}</span> : null}
                            </div>
                          )}
                          <div className="beat-meta">
                            <span>已填脚本: {item.has_script ? '是' : '否'}</span>
                            <span>Beat 数: {item.beat_count}</span>
                            <span>最近生成: {item.last_job_status ?? '未生成'}</span>
                          </div>
                        </div>
                        <div className="row-actions">
                          {editingEpisodeId === item.id ? (
                            <>
                              <button className="button secondary" onClick={cancelEditEpisode} disabled={loadingStage !== 'idle' && loadingStage !== 'updateEpisode'}>
                                <X size={16} />
                                取消
                              </button>
                              <button className="button primary" onClick={() => void updateEpisode(selectedDrama.id, item.id)} disabled={loadingStage !== 'idle' && loadingStage !== 'updateEpisode'}>
                                {loadingStage === 'updateEpisode' ? <LoaderCircle className="spin" size={16} /> : <ShieldCheck size={16} />}
                                保存
                              </button>
                            </>
                          ) : (
                            <>
                              <button className="button secondary" onClick={() => startEditEpisode(item)} disabled={loadingStage !== 'idle' && loadingStage !== 'updateEpisode'}>
                                <Pencil size={16} />
                                改剧集
                              </button>
                              <button className="button secondary" onClick={() => void openEpisode(selectedDrama.id, item.id)} disabled={loadingStage !== 'idle' && loadingStage !== 'openEpisode'}>
                                {loadingStage === 'openEpisode' ? <LoaderCircle className="spin" size={16} /> : <FileAudio size={16} />}
                                进入
                              </button>
                            </>
                          )}
                          <button className="button danger" onClick={() => void deleteEpisode(selectedDrama.id, item.id)} disabled={loadingStage !== 'idle' && loadingStage !== 'deleteEpisode'}>
                            {loadingStage === 'deleteEpisode' ? <LoaderCircle className="spin" size={16} /> : <Trash2 size={16} />}
                            删除
                          </button>
                        </div>
                      </article>
                    ))
                  )}
                </div>
              </section>
            </main>
          ) : null}

          {workspaceView === 'editor' && selectedDrama && selectedEpisode ? (
            <>
              <main className="workspace editor-workspace">
                <section className="panel editor-panel" ref={editorPanelRef}>
                  <div className="panel-head">
                    <div>
                      <p className="panel-kicker">第三步</p>
                      <h2>{selectedDrama.name} / {selectedEpisode.episode}</h2>
                    </div>
                    <button className="button secondary" onClick={() => setWorkspaceView('episodes')}>
                      <ArrowLeft size={16} />
                      返回剧集列表
                    </button>
                  </div>

                  <div className="episode-meta-grid">
                    <label className="field compact">
                      <span>剧集编号</span>
                      <input
                        value={episode}
                        onChange={(event) => setEpisode(event.target.value.toUpperCase())}
                        onBlur={() => void persistEpisodeDraft({ episode })}
                      />
                    </label>
                    <label className="field">
                      <span>剧集名称</span>
                      <input
                        value={episodeName}
                        onChange={(event) => setEpisodeName(event.target.value)}
                        onBlur={() => void persistEpisodeDraft({ name: episodeName })}
                        placeholder="可选"
                      />
                    </label>
                    <label className="field">
                      <span>内容标签</span>
                      <input
                        value={tagInput}
                        onChange={(event) => setTagInput(event.target.value)}
                        onBlur={() => void persistEpisodeDraft({ contentTags: normalizeTags(tagInput) })}
                        placeholder="例如：romantic tension, dominance, ceo romance"
                      />
                    </label>
                  </div>

                  <textarea
                    className="script-box"
                    value={scriptText}
                    onChange={(event) => setScriptText(event.target.value)}
                    onBlur={() => void persistEpisodeDraft({ scriptText })}
                    spellCheck={false}
                  />

                  <div className="action-row sticky-actions">
                    <button className="button secondary" onClick={handleParse} disabled={loadingStage !== 'idle'}>
                      {loadingStage === 'parse' ? <LoaderCircle className="spin" size={16} /> : <AudioLines size={16} />}
                      解析脚本
                    </button>
                    <button className="button primary" onClick={handleGenerate} disabled={loadingStage !== 'idle'}>
                      {loadingStage === 'generate' ? <LoaderCircle className="spin" size={16} /> : <FileAudio size={16} />}
                      生成音频
                    </button>
                    <a className={`button ghost ${!job?.download_url ? 'disabled' : ''}`} href={job?.download_url ?? '#'} aria-disabled={!job?.download_url}>
                      <Download size={16} />
                      下载 ZIP
                    </a>
                    <button className="button secondary" onClick={() => void handlePlayAll()} disabled={loadingStage !== 'idle' || !canPlayAll}>
                      <Play size={16} />
                      {sequenceState.playing
                        ? `停止整集试听${currentSequenceBeat ? ` · B${String(currentSequenceBeat).padStart(2, '0')}` : ''}`
                        : '整集试听'}
                    </button>
                  </div>
                </section>

                <aside className="panel side-panel audio-result-panel" style={editorPanelHeight ? { height: `${editorPanelHeight}px` } : undefined}>
                  <div className="panel-head sticky">
                    <div>
                      <p className="panel-kicker">输出区</p>
                      <h2>逐句音频结果</h2>
                    </div>
                    <div className={`status-pill ${statusTone(job?.status ?? 'pending')}`}>
                      <AudioLines size={14} />
                      <span>{beats.length > 0 ? `已生成 ${completedAudioCount}/${beats.length}` : '待解析'}</span>
                    </div>
                  </div>

                  <div className="audio-result-body">
                    {beats.length === 0 ? (
                      <div className="placeholder-card compact">先解析脚本，再逐条生成和试听每句音频。</div>
                    ) : (
                      <div className="beat-list">
                        {beats.map((beat) => (
                          <article className="beat-card" key={beat.beat}>
                            <div className="beat-card-head">
                              <div>
                                <div className="beat-line">
                                  <strong>
                                    B{String(beat.beat).padStart(2, '0')} · {beat.speaker}
                                  </strong>
                                  <span className={`mini-status ${statusTone(beat.status)}`}>{beat.status}</span>
                                </div>
                                <p>{beat.text}</p>
                              </div>
                              <div className="row-actions">
                                <button className="button tiny secondary" onClick={() => void handlePreviewBeat(beat)} disabled={!beat.output_url}>
                                  <Play size={14} />
                                  试听
                                </button>
                                <button
                                  className="button tiny secondary"
                                  onClick={() => handleRetryBeat(beat.beat)}
                                  disabled={!job || job.status === 'processing' || loadingStage === 'retry'}
                                >
                                  {loadingStage === 'retry' ? <LoaderCircle className="spin" size={14} /> : <RefreshCw size={14} />}
                                  重试
                                </button>
                              </div>
                            </div>
                            <div className="beat-meta">
                              <span>槽位: {beat.slot_id ?? '—'}</span>
                              <span>服务商: {beat.provider ?? '—'}</span>
                              <span>voice_id: {beat.voice_id ?? '—'}</span>
                              <span>时长: {beat.duration_sec ? `${beat.duration_sec.toFixed(2)}s` : '—'}</span>
                              {beat.output_url ? (
                                <a href={beat.output_url} target="_blank" rel="noreferrer">
                                  打开音频
                                </a>
                              ) : null}
                            </div>
                            {beat.error ? <div className="error-text">{beat.error}</div> : null}
                          </article>
                        ))}
                      </div>
                    )}
                  </div>
                </aside>

              </main>

              <section className="panel output-panel role-binding-panel">
                <div className="panel-head">
                  <div>
                    <p className="panel-kicker">角色面板</p>
                    <h2>角色绑定</h2>
                  </div>
                  <div className="status-pill idle">
                    <Sparkles size={14} />
                    <span>{characters.length} 个角色 / 本剧累计绑定 {dramaBindings.length} 个</span>
                  </div>
                </div>

                <div className="duplicate-banner">
                  {duplicateVoiceEntries.map(([voiceId, names]) => (
                    <div key={voiceId} className="duplicate-warning">
                      重复音色警告：`{voiceId}` 被 {names.join('、')} 共用
                    </div>
                  ))}
                </div>

                <div className="binding-preview-list">
                  {characters.length === 0 ? (
                    <div className="placeholder-card compact">先解析这个剧集的脚本。</div>
                  ) : (
                    characters.map((character) => {
                      const options = poolItemsForCharacter(character, config)
                      const isDuplicate = (voiceUsage.get(character.effectiveVoiceId)?.length ?? 0) > 1
                      return (
                        <article key={character.name} className={`character-binding-card ${isDuplicate ? 'row-duplicate' : ''}`}>
                          <div className="character-binding-head">
                            <div className="character-name">
                              <strong>{character.name}</strong>
                              {character.isNarration ? <span className="mini-tag">旁白</span> : null}
                            </div>
                            <button className="button tiny secondary" disabled={loadingStage === 'preview'} onClick={() => void handlePreviewCharacterVoice(character)}>
                              {loadingStage === 'preview' ? <LoaderCircle className="spin" size={14} /> : <Play size={14} />}
                              试听角色
                            </button>
                          </div>

                          <div className="character-binding-meta">
                            <div className="meta-pair">
                              <span>规则槽位</span>
                              <strong>{character.slotId}</strong>
                            </div>
                            <div className="meta-pair">
                              <span>状态</span>
                              <strong>{formatBindingSource(character.bindingSource)}</strong>
                            </div>
                            <div className="meta-pair">
                              <span>固定本剧</span>
                              <strong>已固定</strong>
                            </div>
                          </div>

                          <label className="field">
                            <span>实际音色</span>
                            <select value={character.effectiveVoiceId} onChange={(event) => updateCharacterVoice(character.name, event.target.value)}>
                              {options.map((item) => (
                                <option key={item.pool_item_id} value={item.voice_id}>
                                  {item.voice_name ?? item.voice_id}
                                </option>
                              ))}
                            </select>
                          </label>
                          {isDuplicate ? <div className="duplicate-inline">该音色与其他角色重复</div> : null}
                        </article>
                      )
                    })
                  )}
                </div>
              </section>

              <button className={`floating-queue-button ${isJobDrawerOpen ? 'open' : ''}`} onClick={() => setIsJobDrawerOpen((current) => !current)}>
                <RefreshCw size={16} className={job?.status === 'processing' ? 'spin' : ''} />
                <span>{job ? `生成队列 ${job.completed}/${job.total}` : '生成队列'}</span>
              </button>

              {isJobDrawerOpen ? (
                <section className="panel floating-queue-drawer">
                  <div className="panel-head">
                    <div>
                      <p className="panel-kicker">任务状态</p>
                      <h2>生成队列</h2>
                    </div>
                    <div className="queue-drawer-actions">
                      <div className={`status-pill ${statusTone(job?.status ?? 'pending')}`}>
                        <RefreshCw size={14} className={job?.status === 'processing' ? 'spin' : ''} />
                        <span>{job ? `完成度 ${formatPercent(job.progress)}` : '还没有任务'}</span>
                      </div>
                      <button className="button tiny secondary" onClick={() => setIsJobDrawerOpen(false)}>
                        <X size={14} />
                        收起
                      </button>
                    </div>
                  </div>

                  {job ? (
                    <>
                      <div className="job-summary">
                        <div>
                          <span className="summary-label">任务 ID</span>
                          <strong>{job.job_id}</strong>
                        </div>
                        <div>
                          <span className="summary-label">剧目</span>
                          <strong>{selectedDrama.name}</strong>
                        </div>
                        <div>
                          <span className="summary-label">剧集</span>
                          <strong>{job.episode}</strong>
                        </div>
                        <div>
                          <span className="summary-label">状态</span>
                          <strong>{job.status}</strong>
                        </div>
                      </div>
                      <div className="beat-meta">
                        <span>已生成: {completedAudioCount}/{beats.length || job.total}</span>
                        <span>失败: {failedBeatCount}</span>
                        <span>可下载: {job.download_url ? '是' : '否'}</span>
                      </div>
                    </>
                  ) : (
                    <div className="placeholder-card compact">这个剧集还没有开始生成。</div>
                  )}
                </section>
              ) : null}
            </>
          ) : null}
        </>
      ) : currentTab === 'music' ? (
        <main className="workspace music-workspace">
          <section className="panel editor-panel music-generator-panel">
            <div className="panel-head">
              <div>
                <p className="panel-kicker">生成器</p>
                <h2>新建背景音乐</h2>
              </div>
              <div className={`status-pill ${statusTone(selectedBgmJob?.status ?? 'preparing')}`}>
                <Sparkles size={14} />
                <span>{selectedBgmJob ? formatMusicStatus(selectedBgmJob.status) : '等待创建任务'}</span>
              </div>
            </div>

            <div className="task-create-grid music-meta-grid">
              <label className="field">
                <span>任务名称</span>
                <input value={bgmTitle} onChange={(event) => setBgmTitle(event.target.value)} placeholder="可选，例如：雨夜真相 / 逆袭出场" />
              </label>
              <label className="field compact">
                <span>生成份数</span>
                <select value={bgmVersions} onChange={(event) => setBgmVersions(Number(event.target.value))}>
                  <option value={1}>1 首</option>
                  <option value={2}>2 首</option>
                  <option value={3}>3 首</option>
                </select>
              </label>
            </div>

            <div className="field top-gap">
              <span>常用分类</span>
              <div className="music-category-grid">
                {bgmCategories.length === 0 ? (
                  <div className="placeholder-card compact">正在加载音乐分类...</div>
                ) : (
                  bgmCategories.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      className={`music-category-card ${bgmCategoryId === item.id ? 'active' : ''}`}
                      onClick={() => setBgmCategoryId(item.id)}
                    >
                      <strong>{item.label}</strong>
                      <p>{item.description}</p>
                      <div className="beat-meta">
                        <span>节奏: {item.tempo_hint ?? '--'}</span>
                        <span>能量: {item.energy_hint ?? '--'}</span>
                      </div>
                    </button>
                  ))
                )}
              </div>
            </div>

            <label className="field">
              <span>场景描述</span>
              <textarea
                rows={4}
                value={bgmSceneDescription}
                onChange={(event) => setBgmSceneDescription(event.target.value)}
                placeholder="例如：女主在雨夜得知真相后独自离开，情绪压抑但要有推进感"
              />
            </label>

            <label className="field">
              <span>额外要求</span>
              <textarea
                rows={3}
                value={bgmPromptExtra}
                onChange={(event) => setBgmPromptExtra(event.target.value)}
                placeholder="例如：不要太满，给对白留空间；更现代一点；结尾干净"
              />
            </label>

            {selectedBgmCategory ? (
              <div className="music-hint-card">
                <div className="panel-head compact-panel-head">
                  <div>
                    <p className="panel-kicker">分类说明</p>
                    <h2>{selectedBgmCategory.label}</h2>
                  </div>
                  <span className="mini-status idle">{selectedBgmCategory.use_cases.length} 个常用场景</span>
                </div>
                <div className="beat-meta">
                  <span>节奏: {selectedBgmCategory.tempo_hint ?? '--'}</span>
                  <span>能量: {selectedBgmCategory.energy_hint ?? '--'}</span>
                </div>
                <p className="field-help">{selectedBgmCategory.description}</p>
                <div className="music-tag-cloud">
                  {selectedBgmCategory.use_cases.map((item) => (
                    <span className="mini-status idle" key={item}>
                      {item}
                    </span>
                  ))}
                </div>
                <div className="music-tag-cloud music-tag-cloud-muted">
                  {selectedBgmCategory.prompt_focus.map((item) => (
                    <span className="mini-status working" key={item}>
                      {item}
                    </span>
                  ))}
                </div>
              </div>
            ) : null}

            <div className="sticky-actions music-sticky-actions">
              <div className="action-row music-sticky-action-row">
                <button className="button primary music-generate-button" onClick={() => void handleCreateBgm()} disabled={loadingStage === 'createBgm'}>
                  {loadingStage === 'createBgm' ? <LoaderCircle className="spin" size={16} /> : <Sparkles size={16} />}
                  生成背景音乐
                </button>
              </div>
            </div>
          </section>

          <section className="panel output-panel audio-result-panel music-browser-panel">
            <div className="panel-head">
              <div>
                <p className="panel-kicker">音乐中心</p>
                <h2>{musicBrowseView === 'library' ? '音乐库' : '生成记录'}</h2>
              </div>
              <div className="music-browser-actions">
                <div className="music-view-toggle">
                  <button
                    className={`music-view-button ${musicBrowseView === 'library' ? 'active' : ''}`}
                    onClick={() => setMusicBrowseView('library')}
                    type="button"
                  >
                    <AudioLines size={15} />
                    音乐库
                  </button>
                  <button
                    className={`music-view-button ${musicBrowseView === 'history' ? 'active' : ''}`}
                    onClick={() => setMusicBrowseView('history')}
                    type="button"
                  >
                    <Sparkles size={15} />
                    生成记录
                  </button>
                </div>
                <button
                  className="button secondary"
                  onClick={() => void (musicBrowseView === 'library' ? loadBgmLibrary() : loadBgmJobs())}
                  disabled={loadingStage === 'loadBgmLibrary' || loadingStage === 'loadBgm'}
                >
                  {loadingStage === 'loadBgmLibrary' || loadingStage === 'loadBgm' ? (
                    <LoaderCircle className="spin" size={16} />
                  ) : (
                    <RefreshCw size={16} />
                  )}
                  {musicBrowseView === 'library' ? '刷新音乐库' : '刷新记录'}
                </button>
              </div>
            </div>

            {musicBrowseView === 'library' ? (
              <div className="music-browser-body">
                <div className="music-library-toolbar">
                  <label className="field">
                    <span>搜索音乐</span>
                    <div className="search-shell">
                      <Search size={16} />
                      <input
                        className="search-input"
                        value={bgmLibraryKeyword}
                        onChange={(event) => setBgmLibraryKeyword(event.target.value)}
                        placeholder="按标题、分类、场景描述搜索"
                      />
                    </div>
                  </label>
                  <div className="music-library-stats">
                    <div className="topbar-fact">
                      <span>已入库音乐</span>
                      <strong>{bgmLibraryItems.length} 首</strong>
                    </div>
                    <div className="topbar-fact">
                      <span>当前筛选</span>
                      <strong>{filteredBgmLibraryItems.length} 首</strong>
                    </div>
                  </div>
                </div>

                <div className="filter-row music-filter-row">
                  <span className="filter-label">按分类浏览</span>
                  <div className="music-filter-actions">
                    <div className="filter-chip-group">
                      <button
                        className={`filter-chip ${bgmLibraryFilter === 'all' ? 'active' : ''}`}
                        onClick={() => setBgmLibraryFilter('all')}
                        type="button"
                      >
                        全部 {bgmLibraryItems.length}
                      </button>
                      {bgmCategories
                        .filter((item) => (bgmLibraryCategoryCounts.get(item.id) ?? 0) > 0)
                        .map((item) => (
                          <button
                            className={`filter-chip ${bgmLibraryFilter === item.id ? 'active' : ''}`}
                            key={item.id}
                            onClick={() => setBgmLibraryFilter(item.id)}
                            type="button"
                          >
                            {item.label} {bgmLibraryCategoryCounts.get(item.id) ?? 0}
                          </button>
                        ))}
                    </div>
                    <button
                      className="button secondary music-batch-download"
                      onClick={() => void handleDownloadBgmLibraryCategory()}
                      disabled={bgmLibraryFilter === 'all' || selectedBgmLibraryCategoryCount === 0 || loadingStage === 'downloadBgmLibrary'}
                      type="button"
                    >
                      {loadingStage === 'downloadBgmLibrary' ? <LoaderCircle className="spin" size={16} /> : <Download size={16} />}
                      {bgmLibraryFilter === 'all' || !selectedBgmLibraryCategory
                        ? '选择分类后批量下载'
                        : `批量下载 ${selectedBgmLibraryCategory.label} (${selectedBgmLibraryCategoryCount})`}
                    </button>
                  </div>
                </div>

                <div className="music-library-sections">
                  {bgmLibrarySections.length === 0 ? (
                    <div className="placeholder-card">
                      {bgmLibraryItems.length === 0 ? '音乐库还是空的，先生成一首音乐。' : '当前筛选条件下没有找到音乐。'}
                    </div>
                  ) : (
                    bgmLibrarySections.map((section) => (
                      <section className="music-library-section" key={section.id}>
                        <div className="music-section-head">
                          <div>
                            <p className="panel-kicker">分类</p>
                            <h3>{section.label}</h3>
                          </div>
                          <span className="mini-status idle">{section.items.length} 首</span>
                        </div>
                        <div className="music-library-grid">
                          {section.items.map((item) => {
                            const audioUrl = item.local_mp3_url ?? item.remote_mp3_url ?? undefined
                            const playbackUrl = buildBgmMediaUrl(audioUrl)
                            const downloadUrl = buildBgmMediaUrl(audioUrl, { download: true })
                            return (
                              <article className="pool-card music-library-card" key={item.id}>
                                <div className="pool-card-head">
                                  <div>
                                    <strong>{item.title}</strong>
                                    <p>
                                      时长 {formatDurationMs(item.duration_ms)} · 入库时间 {formatDateTime(item.finished_at ?? item.created_at)}
                                    </p>
                                  </div>
                                  <span className="mini-status idle">{item.file_name ?? `结果 ${item.choice_index + 1}`}</span>
                                </div>

                                {item.scene_description ? <p className="card-meta">{item.scene_description}</p> : null}

                                {playbackUrl ? (
                                  <audio className="music-audio-player" controls preload="none" src={playbackUrl} />
                                ) : (
                                  <div className="placeholder-card compact">音频文件暂不可用</div>
                                )}

                                <div className="beat-meta">
                                  <span>来源任务: {item.job_title}</span>
                                  <span>分类: {item.category_label}</span>
                                  {isAdmin && item.owner_username ? <span>创建人: {item.owner_username}</span> : null}
                                </div>

                                <div className="row-actions">
                                  {downloadUrl ? (
                                    <a className="button primary" href={downloadUrl} download={item.file_name ?? `${item.title}.mp3`}>
                                      <Download size={16} />
                                      下载 MP3
                                    </a>
                                  ) : (
                                    <span className="mini-status bad">MP3 暂不可用</span>
                                  )}
                                  {item.remote_wav_url ? (
                                    <a className="button secondary" href={item.remote_wav_url} rel="noreferrer" target="_blank">
                                      WAV
                                    </a>
                                  ) : null}
                                  {item.remote_flac_url ? (
                                    <a className="button secondary" href={item.remote_flac_url} rel="noreferrer" target="_blank">
                                      FLAC
                                    </a>
                                  ) : null}
                                </div>
                              </article>
                            )
                          })}
                        </div>
                      </section>
                    ))
                  )}
                </div>
              </div>
            ) : (
              <div className="music-job-layout">
                <div className="music-job-list">
                  {bgmJobs.length === 0 ? (
                    <div className="placeholder-card compact">还没有生成记录，先创建一个任务。</div>
                  ) : (
                    bgmJobs.map((item) => (
                      <article
                        key={item.id}
                        className={`list-card music-job-card ${selectedBgmJob?.id === item.id ? 'music-job-card-active' : ''}`}
                        onClick={() => void openBgmJob(item.id)}
                      >
                        <div className="card-title-row">
                          <strong>{item.title}</strong>
                          <span className={`mini-status ${statusTone(item.status)}`}>{formatMusicStatus(item.status)}</span>
                        </div>
                        <p className="card-meta">{item.category_label}</p>
                        <div className="beat-meta">
                          <span>版本数: {item.versions}</span>
                          <span>结果: {item.choices.length}</span>
                          <span>更新时间: {formatDateTime(item.updated_at)}</span>
                        </div>
                      </article>
                    ))
                  )}
                </div>

                <div className="music-job-detail">
                  {selectedBgmJob ? (
                    <>
                      <div className="job-summary">
                        <div>
                          <span className="summary-label">任务名称</span>
                          <strong>{selectedBgmJob.title}</strong>
                        </div>
                        <div>
                          <span className="summary-label">分类</span>
                          <strong>{selectedBgmJob.category_label}</strong>
                        </div>
                        <div>
                          <span className="summary-label">模型</span>
                          <strong>{selectedBgmJob.model_actual ?? selectedBgmJob.model_requested}</strong>
                        </div>
                        <div>
                          <span className="summary-label">状态</span>
                          <strong>{formatMusicStatus(selectedBgmJob.status)}</strong>
                        </div>
                      </div>

                      {selectedBgmJob.scene_description ? (
                        <div className="placeholder-card compact">场景描述：{selectedBgmJob.scene_description}</div>
                      ) : null}

                      {selectedBgmJob.failed_reason ? (
                        <div className="banner error">
                          <CircleAlert size={16} />
                          <span>{selectedBgmJob.failed_reason}</span>
                        </div>
                      ) : null}

                      <details className="music-detail-block">
                        <summary>查看生成参数与提示词</summary>
                        <div className="beat-meta">
                          <span>任务 ID: {selectedBgmJob.id}</span>
                          <span>远端 Task: {selectedBgmJob.remote_task_id}</span>
                          <span>创建时间: {formatDateTime(selectedBgmJob.created_at)}</span>
                          <span>完成时间: {formatDateTime(selectedBgmJob.finished_at)}</span>
                          {isAdmin && selectedBgmJob.owner_username ? <span>创建人: {selectedBgmJob.owner_username}</span> : null}
                        </div>
                        <div className="music-prompt-preview">{selectedBgmJob.prompt_final}</div>
                      </details>

                      <div className="music-choice-grid">
                        {selectedBgmJob.choices.length === 0 ? (
                          <div className="placeholder-card compact">任务完成后，这里会显示可试听和下载的音频。</div>
                        ) : (
                          selectedBgmJob.choices.map((choice, index) => {
                            const audioUrl = choice.local_mp3_url ?? choice.remote_mp3_url ?? undefined
                            const playbackUrl = buildBgmMediaUrl(audioUrl)
                            const downloadUrl = buildBgmMediaUrl(audioUrl, { download: true })
                            return (
                              <article className="pool-card music-choice-card" key={`${selectedBgmJob.id}_${choice.id ?? index}`}>
                                <div className="pool-card-head">
                                  <div>
                                    <strong>结果 {index + 1}</strong>
                                    <p>
                                      时长 {formatDurationMs(choice.duration_ms)} · {choice.id ?? '无 ID'}
                                    </p>
                                  </div>
                                  <span className="mini-status idle">{choice.file_name ?? 'mp3'}</span>
                                </div>

                                {playbackUrl ? (
                                  <audio className="music-audio-player" controls preload="none" src={playbackUrl} />
                                ) : (
                                  <div className="placeholder-card compact">音频文件暂不可用</div>
                                )}

                                <div className="row-actions">
                                  {downloadUrl ? (
                                    <a className="button primary" href={downloadUrl} download={choice.file_name ?? `bgm_${index + 1}.mp3`}>
                                      <Download size={16} />
                                      下载 MP3
                                    </a>
                                  ) : (
                                    <span className="mini-status bad">MP3 暂不可用</span>
                                  )}
                                  {choice.remote_wav_url ? (
                                    <a className="button secondary" href={choice.remote_wav_url} target="_blank" rel="noreferrer">
                                      WAV
                                    </a>
                                  ) : null}
                                  {choice.remote_flac_url ? (
                                    <a className="button secondary" href={choice.remote_flac_url} target="_blank" rel="noreferrer">
                                      FLAC
                                    </a>
                                  ) : null}
                                </div>
                              </article>
                            )
                          })
                        )}
                      </div>
                    </>
                  ) : (
                    <div className="placeholder-card">从左侧生成记录中选择一条，查看状态和可下载结果。</div>
                  )}
                </div>
              </div>
            )}
          </section>
        </main>
      ) : currentTab === 'config' ? (
        <main className="workspace config-workspace">
          <section className="panel editor-panel full-span">
            <div className="panel-head">
              <div>
                <p className="panel-kicker">服务商</p>
                <h2>TTS 模型与服务商</h2>
              </div>
              <div className="action-row compact-actions">
                <button className="button secondary" onClick={handleReloadVoices} disabled={loadingStage !== 'idle'}>
                  {loadingStage === 'loadVoices' ? <LoaderCircle className="spin" size={16} /> : <RefreshCw size={16} />}
                  刷新豆包音色
                </button>
                <button className="button primary" onClick={handleSaveConfig} disabled={!config || loadingStage !== 'idle'}>
                  {loadingStage === 'saveConfig' ? <LoaderCircle className="spin" size={16} /> : <Settings2 size={16} />}
                  保存配置
                </button>
              </div>
            </div>

            <div className="provider-grid">
              {providers.map((provider) => (
                <div className="provider-card" key={provider.id}>
                  <div className="provider-card-head">
                    <div>
                      <strong>{provider.label}</strong>
                      <p>{provider.description || '暂无说明'}</p>
                    </div>
                    <label className="lock-toggle">
                      <input
                        type="checkbox"
                        checked={provider.enabled}
                        onChange={(event) => updateProvider(provider.id, { enabled: event.target.checked })}
                      />
                      <span>启用</span>
                    </label>
                  </div>
                  <div className="provider-form">
                    <label className="field">
                      <span>模型名</span>
                      <input value={provider.model_name ?? ''} onChange={(event) => updateProvider(provider.id, { model_name: event.target.value })} />
                    </label>
                    <label className="field">
                      <span>资源 ID</span>
                      <input value={provider.resource_id ?? ''} onChange={(event) => updateProvider(provider.id, { resource_id: event.target.value })} />
                    </label>
                    <label className="field">
                      <span>每千字符费用</span>
                      <input
                        type="number"
                        min="0"
                        step="0.0001"
                        value={provider.price_per_1k_chars ?? 0}
                        onChange={(event) => updateProvider(provider.id, { price_per_1k_chars: Number(event.target.value || 0) })}
                      />
                    </label>
                    <label className="lock-toggle">
                      <input type="radio" checked={provider.is_default} onChange={() => updateProvider(provider.id, { is_default: true })} />
                      <span>设为默认服务商</span>
                    </label>
                  </div>
                </div>
              ))}
              <div className="provider-card provider-card-accent">
                <div className="provider-card-head">
                  <div>
                    <strong>全局合成参数</strong>
                    <p>当前作为默认语速，未给单个音色单独设置时统一生效。</p>
                  </div>
                  <span className="mini-status idle">全局</span>
                </div>
                <div className="provider-form">
                  <label className="field">
                    <span>全局语速</span>
                    <input
                      type="number"
                      min="-50"
                      max="100"
                      step="1"
                      value={config?.defaults.speech_rate ?? ''}
                      onChange={(event) =>
                        updateDefaults({
                          speech_rate: event.target.value === '' ? null : Number(event.target.value),
                        })
                      }
                      placeholder="留空使用服务商默认值"
                    />
                  </label>
                  <p className="field-help">豆包支持语速调整，建议范围 -50 到 100，`0` 接近默认速度。</p>
                  <div className="action-row compact-actions">
                    <button
                      className="button secondary"
                      disabled={loadingStage === 'preview' || !globalPreviewItem}
                      onClick={() => void handlePreviewGlobalSpeechRate()}
                    >
                      {loadingStage === 'preview' ? <LoaderCircle className="spin" size={16} /> : <Play size={16} />}
                      试听当前语速
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <div className="panel-head">
              <div>
                <p className="panel-kicker">规则</p>
                <h2>分配规则</h2>
              </div>
            </div>

            <div className="rules-panel">
              <label className="lock-toggle">
                <input
                  type="checkbox"
                  checked={config?.rules.romance_male_min_young ?? true}
                  onChange={(event) =>
                    config &&
                    void persistConfig({
                      ...config,
                      rules: {
                        ...config.rules,
                        romance_male_min_young: event.target.checked,
                      },
                    })
                  }
                />
                <span>浪漫题材男性 teen 升格到 young</span>
              </label>
              <div className="age-rule-grid">
                {AGE_RULES.map((item) => (
                  <div key={item.key} className="age-rule-card">
                    <strong>{item.label}</strong>
                    <span>{item.range}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="panel output-panel full-span">
            <div className="panel-head">
              <div>
                <p className="panel-kicker">角色音色池</p>
                <h2>按性别 + 年龄段配置多个音色</h2>
              </div>
              <div className="status-pill idle">
                <AudioLines size={14} />
                <span>{availableVoices.length} 个豆包英文音色</span>
              </div>
            </div>

            <div className="pool-grid">
              {voiceSlots.map((slot) => {
                const pool = config?.voice_pools[slot.id]
                return (
                  <article className="pool-card" key={slot.id}>
                    <div className="pool-card-head">
                      <div>
                        <strong>{slot.label}</strong>
                        <p>
                          {slot.id} · 年龄段 {AGE_RULES.find((item) => slot.id.endsWith(item.key))?.range ?? '未定义'}
                        </p>
                      </div>
                      <span className="mini-status idle">{pool?.items.length ?? 0} 个</span>
                    </div>

                    <div className="pool-toolbar">
                      <button className="button secondary" onClick={() => openVoicePicker(slot.id)}>
                        <Plus size={16} />
                        新增音色
                      </button>
                    </div>

                    <div className="pool-item-list">
                      {pool?.items.map((item) => (
                        <div className="pool-item" key={item.pool_item_id}>
                          <div className="pool-item-main">
                            <div>
                              <strong>{item.voice_name ?? item.voice_id}</strong>
                              <p>{item.voice_id}</p>
                            </div>
                            <button className="button tiny secondary" disabled={loadingStage === 'preview'} onClick={() => void handlePreviewVoice(item)}>
                              <Play size={14} />
                              试听
                            </button>
                          </div>
                          <div className="pool-item-actions">
                            <label className="lock-toggle">
                              <input
                                type="checkbox"
                                checked={item.enabled}
                                onChange={(event) => updatePoolItem(slot.id, item.pool_item_id, { enabled: event.target.checked })}
                              />
                              <span>启用</span>
                            </label>
                            <input
                              className="inline-input"
                              value={item.note ?? ''}
                              onChange={(event) => updatePoolItem(slot.id, item.pool_item_id, { note: event.target.value })}
                              placeholder="备注"
                            />
                            <button className="button tiny ghost" onClick={() => removePoolItem(slot.id, item.pool_item_id)}>
                              移除
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </article>
                )
              })}
            </div>
          </section>
        </main>
      ) : currentTab === 'users' ? (
        <main className="workspace single-column">
          <section className="panel editor-panel">
            <div className="panel-head">
              <div>
                <p className="panel-kicker">账号与权限</p>
                <h2>账号管理</h2>
              </div>
              <div className="action-row compact-actions">
                <button className="button secondary" onClick={() => void loadUsers()} disabled={loadingStage !== 'idle' && loadingStage !== 'loadUsers'}>
                  {loadingStage === 'loadUsers' ? <LoaderCircle className="spin" size={16} /> : <RefreshCw size={16} />}
                  刷新账号列表
                </button>
              </div>
            </div>

            <div className="task-create-grid account-create-grid">
              <label className="field">
                <span>用户名</span>
                <input value={newUsername} onChange={(event) => setNewUsername(event.target.value)} placeholder="新账号用户名" />
              </label>
              <label className="field">
                <span>初始密码</span>
                <input
                  type="password"
                  value={newUserPassword}
                  onChange={(event) => setNewUserPassword(event.target.value)}
                  placeholder="至少 6 位"
                />
              </label>
              <label className="field compact">
                <span>角色</span>
                <select value={newUserRole} onChange={(event) => setNewUserRole(event.target.value as UserRole)}>
                  <option value="user">用户</option>
                  <option value="admin">超级管理员</option>
                </select>
              </label>
              <button className="button primary align-end" onClick={() => void handleCreateUser()} disabled={loadingStage !== 'idle' && loadingStage !== 'createUser'}>
                {loadingStage === 'createUser' ? <LoaderCircle className="spin" size={16} /> : <Plus size={16} />}
                新建账号
              </button>
            </div>

            <div className="card-list top-gap">
              {users.length === 0 ? (
                <div className="placeholder-card">还没有账号数据。</div>
              ) : (
                users.map((user) => (
                  <article className="list-card account-card" key={user.id}>
                    <div>
                      <div className="card-title-row">
                        <strong>{user.username}</strong>
                        <span className={`mini-status ${user.active ? 'good' : 'bad'}`}>{user.active ? '启用中' : '已停用'}</span>
                        <span className="mini-status idle">{user.role === 'admin' ? '超级管理员' : '用户'}</span>
                      </div>
                      <div className="beat-meta">
                        <span>ID: {user.id}</span>
                        <span>创建时间: {new Date(user.created_at).toLocaleString('zh-CN')}</span>
                        <span>更新时间: {new Date(user.updated_at).toLocaleString('zh-CN')}</span>
                      </div>
                    </div>
                    <div className="row-actions">
                      <label className="field compact inline-select">
                        <span>角色</span>
                        <select
                          value={user.role}
                          onChange={(event) => void handleUpdateUser(user.id, { role: event.target.value as UserRole })}
                          disabled={loadingStage === 'updateUser'}
                        >
                          <option value="user">用户</option>
                          <option value="admin">超级管理员</option>
                        </select>
                      </label>
                      <button
                        className="button secondary"
                        onClick={() => void handleUpdateUser(user.id, { active: !user.active })}
                        disabled={loadingStage === 'updateUser'}
                      >
                        {user.active ? '停用' : '启用'}
                      </button>
                      <button className="button secondary" onClick={() => void handleResetPassword(user.id, user.username)} disabled={loadingStage === 'updateUser'}>
                        <UserCog size={16} />
                        改密码
                      </button>
                      <button
                        className="button danger"
                        onClick={() => void handleDeleteUser(user.id, user.username)}
                        disabled={loadingStage === 'deleteUser' || currentUser.id === user.id}
                      >
                        <Trash2 size={16} />
                        删除
                      </button>
                    </div>
                  </article>
                ))
              )}
            </div>
          </section>
        </main>
      ) : (
        <main className="workspace single-column">
          <section className="panel editor-panel">
            <div className="panel-head">
              <div>
                <p className="panel-kicker">统计维度</p>
                <h2>TTS 用量统计</h2>
              </div>
              <div className="action-row compact-actions">
                <button className="button secondary" onClick={() => void loadUsage()} disabled={loadingStage !== 'idle' && loadingStage !== 'loadUsage'}>
                  {loadingStage === 'loadUsage' ? <LoaderCircle className="spin" size={16} /> : <RefreshCw size={16} />}
                  刷新统计
                </button>
              </div>
            </div>

            <div className="task-create-grid usage-filter-grid">
              <label className="field compact">
                <span>开始日期</span>
                <input type="date" value={usageStartDate} onChange={(event) => setUsageStartDate(event.target.value)} />
              </label>
              <label className="field compact">
                <span>结束日期</span>
                <input type="date" value={usageEndDate} onChange={(event) => setUsageEndDate(event.target.value)} />
              </label>
              <button className="button primary align-end" onClick={() => void loadUsage()} disabled={loadingStage !== 'idle' && loadingStage !== 'loadUsage'}>
                {loadingStage === 'loadUsage' ? <LoaderCircle className="spin" size={16} /> : <BarChart3 size={16} />}
                查询统计
              </button>
            </div>

            <div className="card-list top-gap">
              <div className="usage-summary-grid">
                <div className="topbar-fact">
                  <span>总请求次数</span>
                  <strong>{usageSummary?.total_request_count ?? 0}</strong>
                </div>
                <div className="topbar-fact">
                  <span>总字符数</span>
                  <strong>{usageSummary?.total_characters ?? 0}</strong>
                </div>
                <div className="topbar-fact">
                  <span>总费用</span>
                  <strong>{formatCost(usageSummary?.total_cost ?? 0)}</strong>
                </div>
              </div>

              <div className="table-shell">
                <table className="character-table usage-table">
                  <thead>
                    <tr>
                      <th>日期</th>
                      <th>用户</th>
                      <th>剧名</th>
                      <th>模型提供方</th>
                      <th>字符数</th>
                      <th>费用</th>
                      <th>请求次数</th>
                    </tr>
                  </thead>
                  <tbody>
                    {usageSummary?.items.length ? (
                      usageSummary.items.map((item, index) => (
                        <tr key={`${item.date}_${item.username}_${item.drama_id}_${item.provider}_${index}`}>
                          <td>{item.date}</td>
                          <td>{item.username ?? '未知用户'}</td>
                          <td>{item.drama_name ?? '未知剧目'}</td>
                          <td>{item.provider}</td>
                          <td>{item.characters}</td>
                          <td>{formatCost(item.cost)}</td>
                          <td>{item.request_count}</td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={7} className="empty-cell">当前筛选条件下还没有统计数据。</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>
        </main>
      )}

      {voicePicker && pickerSlotPool ? (
        <div className="modal-overlay" onClick={closeVoicePicker}>
          <div className="modal-card" onClick={(event) => event.stopPropagation()}>
            <div className="modal-head">
              <div>
                <p className="panel-kicker">新增音色</p>
                <h2>{pickerSlotPool.label}</h2>
                <p className="card-meta">支持搜索、试听、批量勾选后一次加入。</p>
              </div>
              <button className="button secondary" onClick={closeVoicePicker}>
                <X size={16} />
                关闭
              </button>
            </div>

            <label className="field">
              <span>搜索音色</span>
              <div className="search-shell">
                <Search size={16} />
                <input
                  className="search-input"
                  value={voicePicker.keyword}
                  onChange={(event) => setVoicePickerKeyword(event.target.value)}
                  placeholder="输入音色名、voice_id、性别、风格关键词"
                />
              </div>
            </label>

            <div className="filter-row">
              <span className="filter-label">性别筛选</span>
              <div className="filter-chip-group">
                <button className={`filter-chip ${voicePicker.gender === 'all' ? 'active' : ''}`} onClick={() => setVoicePickerGender('all')}>
                  全部
                </button>
                <button className={`filter-chip ${voicePicker.gender === 'male' ? 'active' : ''}`} onClick={() => setVoicePickerGender('male')}>
                  male
                </button>
                <button className={`filter-chip ${voicePicker.gender === 'female' ? 'active' : ''}`} onClick={() => setVoicePickerGender('female')}>
                  female
                </button>
              </div>
            </div>

            <div className="modal-action-row">
              <span className="mini-status idle">已选 {voicePicker.selectedVoiceIds.length} 个</span>
              <button className="button primary" disabled={voicePicker.selectedVoiceIds.length === 0} onClick={addSelectedVoicesToPool}>
                <Plus size={16} />
                加入所选音色
              </button>
            </div>

            <div className="picker-list">
              {pickerAvailableVoices.length === 0 ? (
                <div className="placeholder-card compact">没有可加入的音色，可能已全部加入或搜索无结果。</div>
              ) : (
                pickerAvailableVoices.map((voice) => {
                  const checked = voicePicker.selectedVoiceIds.includes(voice.voice_id)
                  return (
                    <article className={`picker-card ${checked ? 'picker-card-selected' : ''}`} key={voice.voice_id}>
                      <label className="picker-check">
                        <input type="checkbox" checked={checked} onChange={() => toggleVoicePickerSelection(voice.voice_id)} />
                        <div>
                          <strong>{voice.voice_name}</strong>
                          <p>{voice.voice_id}</p>
                        </div>
                      </label>
                      <div className="beat-meta">
                        <span>{voice.gender}</span>
                        <span>{voice.age ?? '未知年龄'}</span>
                        <span>{voice.style ?? '无风格标签'}</span>
                      </div>
                      <div className="picker-actions">
                        <button
                          className="button tiny secondary"
                          disabled={loadingStage === 'preview'}
                          onClick={() =>
                            void handlePreviewVoice({
                              pool_item_id: `preview_${voice.voice_id}`,
                              provider: voice.provider,
                              voice_id: voice.voice_id,
                              voice_name: voice.voice_name,
                              resource_id: voice.resource_id,
                              speech_rate: null,
                              volume: null,
                              enabled: true,
                              note: null,
                            })
                          }
                        >
                          {loadingStage === 'preview' ? <LoaderCircle className="spin" size={14} /> : <Play size={14} />}
                          试听
                        </button>
                      </div>
                    </article>
                  )
                })
              )}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}
