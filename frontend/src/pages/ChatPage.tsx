'use client';

import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Send, Loader2, Sparkles, Shield, X,
  MoreVertical, Copy, AlertCircle, Target, Brain, Leaf,
  Utensils, Sun, ClipboardList, Pencil, Trash2, Download, RotateCcw
} from 'lucide-react';
import { useForm } from 'react-hook-form';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Avatar } from '../components/ui/Avatar';
import { Modal } from '../components/ui/Modal';
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator } from '../components/ui/DropdownMenu';
import { toast } from 'react-hot-toast';

interface Message {
  id: number;
  role: 'user' | 'assistant' | 'system';
  content: string;
  content_type: 'text' | 'structured' | 'tool_call' | 'tool_result';
  structured_data?: any;
  safety_alerts?: any[];
  tokens_used?: number;
  created_at: string;
  is_streaming?: boolean;
}

interface Conversation {
  id: number;
  title: string | null;
  status: string;
  language: string;
  message_count: number;
  created_at: string;
}

const quickActions = [
  { label: 'Analyze my symptoms', icon: Brain, action: "I'd like to describe my symptoms for analysis" },
  { label: 'Dosha assessment', icon: Target, action: "I'd like to take a dosha assessment" },
  { label: 'Dietary guidance', icon: Utensils, action: 'Can you provide personalized dietary recommendations?' },
  { label: 'Herbal formulations', icon: Leaf, action: 'What herbal formulations would you recommend for me?' },
  { label: 'Daily routine', icon: Sun, action: 'Help me create a daily Ayurvedic routine' },
  { label: 'Stress management', icon: Brain, action: 'I need help managing stress and anxiety' },
];

/**
 * Coerce any value to a string without ever throwing.
 *
 * Strings pass through untouched, so pasted text is never dropped;
 * null/undefined become ''; numbers/booleans/bigints are stringified;
 * objects and functions have no meaningful text form and become ''.
 * Used in place of bare `.trim()` calls on values that may be undefined
 * (react-hook-form state, API payloads, malformed history entries).
 */
function asText(value: unknown): string {
  if (typeof value === 'string') return value;
  if (value === null || value === undefined) return '';
  if (
    typeof value === 'number' ||
    typeof value === 'boolean' ||
    typeof value === 'bigint'
  ) {
    return String(value);
  }
  return '';
}

/** Render a timestamp defensively: missing/invalid dates show nothing instead of throwing. */
function formatTime(value: unknown): string {
  const date = new Date(asText(value));
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/** Render a date defensively (used by the chat export). */
function formatDate(value: unknown): string {
  const date = new Date(asText(value));
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleString();
}

/** Normalize one message from the API or conversation history so rendering never crashes. */
function normalizeMessage(raw: unknown, index: number): Message | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const m = raw as Record<string, unknown>;
  const role =
    m.role === 'user' || m.role === 'system' || m.role === 'assistant'
      ? m.role
      : 'assistant';
  const contentType =
    m.content_type === 'structured' ||
    m.content_type === 'tool_call' ||
    m.content_type === 'tool_result'
      ? m.content_type
      : 'text';
  return {
    id: typeof m.id === 'number' ? m.id : Date.now() + index,
    role,
    content: asText(m.content),
    content_type: contentType,
    structured_data:
      m.structured_data && typeof m.structured_data === 'object'
        ? m.structured_data
        : undefined,
    safety_alerts: Array.isArray(m.safety_alerts) ? m.safety_alerts : [],
    tokens_used: typeof m.tokens_used === 'number' ? m.tokens_used : undefined,
    created_at: asText(m.created_at) || new Date().toISOString(),
  };
}

/** Normalize one conversation summary from the API so the sidebar never crashes. */
function normalizeConversation(raw: unknown): Conversation | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const c = raw as Record<string, unknown>;
  const id = typeof c.id === 'number' ? c.id : 0;
  if (id <= 0) return null;
  return {
    id,
    title: asText(c.title).trim() || null,
    status: asText(c.status) || 'active',
    language: asText(c.language) || 'en',
    message_count: typeof c.message_count === 'number' ? c.message_count : 0,
    created_at: asText(c.created_at) || new Date().toISOString(),
  };
}

/** Keep only well-formed safety alert objects from an API payload. */
function normalizeAlerts(value: unknown): any[] {
  if (!Array.isArray(value)) return [];
  return value.filter(
    (a) => a && typeof a === 'object' && !Array.isArray(a)
  );
}

/** One context-aware prompt returned by GET /api/ai/suggestions. */
interface Suggestion {
  id: string;
  text: string;
  group: string;
}

/**
 * Read a JSON body without ever throwing, then build a readable message from
 * the response. The backend always answers with `message`/`error`; a proxy
 * that answers with an empty body (Vite's 404) must not crash the UI either.
 */
async function readJson(response: Response): Promise<any | null> {
  let text = '';
  try {
    text = await response.text();
  } catch {
    return null;
  }
  if (!text.trim()) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function apiError(response: Response, data: any, fallback: string): string {
  if (data && typeof data.message === 'string' && data.message) return data.message;
  if (data && typeof data.error === 'string' && data.error && data.error !== 'not_found') {
    return data.error;
  }
  if (response.status === 404) return `${fallback}: conversation no longer exists.`;
  if (response.status === 401) return 'Your session has expired. Please sign in again.';
  if (!data) return `${fallback} (HTTP ${response.status})`;
  return `${fallback} (HTTP ${response.status})`;
}

/** Authenticated fetch for the conversation endpoints. */
async function chatApi(path: string, init: RequestInit = {}) {
  const token = localStorage.getItem('access_token');
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.headers || {}),
    },
  });
  const data = await readJson(response);
  return { response, data };
}

/**
 * Pull the model's trailing `FOLLOW-UPS: a | b | c` line out of a reply.
 *
 * The backend prompt asks the model to end with that line when it wants the
 * user to pick between things; we turn each option into a tappable chip and
 * strip the line so the user never sees the protocol itself.
 */
function splitFollowUps(content: string): { body: string; followUps: string[] } {
  const match = /^\s*FOLLOW-UPS:\s*(.+)$/m.exec(content);
  if (!match) return { body: content, followUps: [] };
  const followUps = match[1]
    .split('|')
    .map((s) => s.trim())
    .filter(Boolean)
    .slice(0, 4);
  const body = content.replace(match[0], '').replace(/\n{3,}/g, '\n\n').trimEnd();
  return { body, followUps };
}

/** Inline formatting only: **bold**, `code`. Deliberately not a markdown parser. */
function renderInline(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  const regex = /(\*\*[^*\n]+\*\*|`[^`\n]+`)/g;
  let last = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = regex.exec(text)) !== null) {
    if (match.index > last) parts.push(text.slice(last, match.index));
    const token = match[0];
    if (token.startsWith('**')) {
      parts.push(<strong key={key++} className="font-semibold">{token.slice(2, -2)}</strong>);
    } else {
      parts.push(
        <code key={key++} className="px-1 py-0.5 rounded bg-sage-100 text-[0.9em]">
          {token.slice(1, -1)}
        </code>
      );
    }
    last = match.index + token.length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

/**
 * Markdown-lite: bullet lines become a list, `**bold**` and backticks are
 * honoured, everything else stays plain text. Long replies are collapsed with
 * a Read more toggle rather than truncated by CSS.
 */
function AssistantBody({
  content,
  onPick,
}: {
  content: string;
  onPick: (text: string) => void;
}) {
  const { body, followUps } = splitFollowUps(content);
  const [expanded, setExpanded] = useState(false);

  const COLLAPSE_AT = 700;
  const collapsible = body.length > COLLAPSE_AT;
  let shown = body;
  if (collapsible && !expanded) {
    const cut = body.lastIndexOf(' ', COLLAPSE_AT);
    shown = `${body.slice(0, cut > 200 ? cut : COLLAPSE_AT).trimEnd()}…`;
  }

  const lines = shown.split('\n');
  const blocks: React.ReactNode[] = [];
  let bulletBuffer: string[] = [];
  const flushBullets = () => {
    if (bulletBuffer.length === 0) return;
    const items = bulletBuffer;
    bulletBuffer = [];
    blocks.push(
      <ul key={`ul-${blocks.length}`} className="list-disc pl-5 space-y-1 my-1.5">
        {items.map((item, i) => (
          <li key={i}>{renderInline(item)}</li>
        ))}
      </ul>
    );
  };
  lines.forEach((line, i) => {
    const trimmed = line.trim();
    if (/^[-*•]\s+/.test(trimmed)) {
      bulletBuffer.push(trimmed.replace(/^[-*•]\s+/, ''));
      return;
    }
    flushBullets();
    if (trimmed) {
      blocks.push(
        <p key={`p-${i}`} className="my-1.5 leading-relaxed">
          {renderInline(line)}
        </p>
      );
    }
  });
  flushBullets();

  return (
    <div data-testid="assistant-body">
      <div className="text-sm">{blocks}</div>
      {collapsible && (
        <button
          type="button"
          onClick={() => setExpanded((e) => !e)}
          className="mt-1 text-xs font-semibold text-ayurveda-700 dark:text-ayurveda-300 hover:underline underline-offset-2"
        >
          {expanded ? 'Show less' : 'Read more'}
        </button>
      )}
      {followUps.length > 0 && (
        <div className="flex flex-wrap gap-2 mt-3 pt-3 border-t border-sage-100" data-testid="follow-up-chips">
          {followUps.map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => onPick(option)}
              className="px-3 py-1.5 rounded-full text-xs font-medium bg-ayurveda-50 dark:bg-ayurveda-950 text-ayurveda-800 dark:text-ayurveda-300 border border-ayurveda-200 dark:border-ayurveda-900 hover:bg-ayurveda-100 dark:hover:bg-ayurveda-900 transition"
            >
              {option}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export function ChatPage() {
  const { user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  // --- conversation list -------------------------------------------------
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [listState, setListState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [listError, setListError] = useState<string | null>(null);

  // --- current thread ----------------------------------------------------
  /** id 0 = a local, not-yet-persisted draft; null = nothing opened yet. */
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [threadState, setThreadState] = useState<'idle' | 'loading' | 'ready' | 'error'>('idle');
  const [threadError, setThreadError] = useState<string | null>(null);

  const [isStreaming, setIsStreaming] = useState(false);
  const [showSidebar, setShowSidebar] = useState(true);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const presetHandled = useRef(false);
  /** Monotonic id for thread loads so a slow response can never overwrite a newer one. */
  const threadSeq = useRef(0);
  const renameInputRef = useRef<HTMLInputElement>(null);

  // --- rename dialog -----------------------------------------------------
  const [renameFor, setRenameFor] = useState<Conversation | null>(null);
  const [renameValue, setRenameValue] = useState('');
  const [renameError, setRenameError] = useState<string | null>(null);
  const [renameSaving, setRenameSaving] = useState(false);

  // --- delete / clear confirmation ---------------------------------------
  const [confirmFor, setConfirmFor] = useState<Conversation | null>(null);
  const [confirmKind, setConfirmKind] = useState<'delete' | 'clear'>('delete');
  const [confirmError, setConfirmError] = useState<string | null>(null);
  const [confirmSaving, setConfirmSaving] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    setValue,
  } = useForm({
    defaultValues: { message: '' },
  });

  // Register the field once so we can MERGE refs instead of overriding
  // react-hook-form's ref. Overriding it (ref={textareaRef} after
  // {...register('message')}) left RHF holding a placeholder ref with no
  // .value, so every change/paste event stored `undefined` as the field
  // value and watch('message').trim() crashed the page.
  const { ref: setMessageFieldRef, ...messageField } = register('message');

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  useEffect(() => {
    fetchConversations();
    fetchSuggestions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /**
   * Context-aware suggested prompts from the backend. These are real texts to
   * send to the model — nothing here is answered locally. If the endpoint
   * fails the chat still works, just without chips.
   */
  const fetchSuggestions = async () => {
    try {
      const { response, data } = await chatApi('/api/ai/suggestions');
      if (!response.ok) return;
      const list: unknown[] = Array.isArray(data?.suggestions) ? data.suggestions : [];
      const clean = list
        .map((raw) => {
          if (!raw || typeof raw !== 'object') return null;
          const s = raw as Record<string, unknown>;
          const text = asText(s.text).trim();
          if (!text) return null;
          return {
            id: asText(s.id) || text,
            text,
            group: asText(s.group) || 'wellness',
          } satisfies Suggestion;
        })
        .filter((s): s is Suggestion => s !== null);
      setSuggestions(clean);
    } catch {
      /* suggestions are optional — the input still works without them */
    }
  };

  /**
   * "Ask AI about this result" on the Results page navigates here with a
   * pre-built question in router state. Send it once, then clear the state so
   * a refresh does not fire a duplicate message.
   */
  useEffect(() => {
    const preset = (location.state as { preset?: unknown } | null)?.preset;
    const text = asText(preset).trim();
    if (!text || presetHandled.current) return;
    presetHandled.current = true;
    window.history.replaceState({}, '');
    handleQuickAction(text);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.state]);

  /** Load the sidebar list. Returns the parsed list so callers can re-read it. */
  const loadConversationList = async (): Promise<Conversation[]> => {
    const { response, data } = await chatApi('/api/ai/conversations?limit=20');
    if (!response.ok) throw new Error(apiError(response, data, 'Failed to load conversations'));
    const list: unknown[] = Array.isArray(data?.conversations) ? data.conversations : [];
    return list
      .map(normalizeConversation)
      .filter((c): c is Conversation => c !== null);
  };

  const fetchConversations = async () => {
    setListState('loading');
    setListError(null);
    try {
      const list = await loadConversationList();
      setConversations(list);
      setListState('ready');
    } catch (error) {
      setListState('error');
      setListError(error instanceof Error ? error.message : 'Failed to load conversations');
    }
  };

  const handleNewConversation = () => {
    // Invalidate any in-flight thread load so it cannot repaint this view.
    threadSeq.current += 1;
    setCurrentConversation(null);
    setMessages([]);
    setThreadState('idle');
    setThreadError(null);
    if (window.innerWidth < 1024) setShowSidebar(false);
  };

  const handleSelectConversation = async (conv: Conversation) => {
    const seq = ++threadSeq.current;
    setCurrentConversation(conv);
    setMessages([]);
    setThreadState('loading');
    setThreadError(null);
    if (window.innerWidth < 1024) setShowSidebar(false);

    try {
      const { response, data } = await chatApi(
        `/api/ai/conversations/${conv.id}?messages=true`
      );
      if (seq !== threadSeq.current) return; // a newer selection already won
      if (!response.ok) throw new Error(apiError(response, data, 'Failed to load messages'));
      const list: unknown[] = Array.isArray(data?.conversation?.messages)
        ? data.conversation.messages
        : [];
      setMessages(
        list
          .map(normalizeMessage)
          .filter((m): m is Message => m !== null)
      );
      // Re-sync the row itself: title / count may have changed server-side.
      const serverConv = normalizeConversation(data?.conversation);
      if (serverConv) {
        setCurrentConversation(serverConv);
        setConversations((prev) =>
          prev.map((c) => (c.id === serverConv.id ? { ...c, title: serverConv.title, message_count: serverConv.message_count } : c))
        );
      }
      setThreadState('ready');
    } catch (error) {
      if (seq !== threadSeq.current) return;
      setThreadState('error');
      setThreadError(error instanceof Error ? error.message : 'Failed to load messages');
    }
  };

  /** Retry handler for the thread error panel. */
  const retryThread = () => {
    if (currentConversation && currentConversation.id > 0) {
      handleSelectConversation(currentConversation);
    } else {
      setThreadState('idle');
      setThreadError(null);
    }
  };

  // --- rename -------------------------------------------------------------

  const openRename = (conv: Conversation) => {
    setRenameFor(conv);
    setRenameValue(conv.title || '');
    setRenameError(null);
    setRenameSaving(false);
  };

  const closeRename = () => {
    if (renameSaving) return;
    setRenameFor(null);
    setRenameError(null);
  };

  const submitRename = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!renameFor) return;
    const title = renameValue.trim();
    if (!title) {
      setRenameError('Title cannot be empty.');
      return;
    }
    if (title.length > 500) {
      setRenameError('Title must be 500 characters or fewer.');
      return;
    }

    setRenameSaving(true);
    setRenameError(null);
    try {
      const { response, data } = await chatApi(`/api/ai/conversations/${renameFor.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ title }),
      });
      if (!response.ok) throw new Error(apiError(response, data, 'Rename failed'));
      const updated = normalizeConversation(data?.conversation) || { ...renameFor, title };
      const id = renameFor.id;

      // Update every place the title appears at once: sidebar row, thread
      // header, and the currently open thread if it is the one being renamed.
      setConversations((prev) => prev.map((c) => (c.id === id ? updated : c)));
      setCurrentConversation((prev) => (prev && prev.id === id ? { ...prev, title: updated.title } : prev));

      setRenameFor(null);
      toast.success('Conversation renamed');
    } catch (error) {
      setRenameError(error instanceof Error ? error.message : 'Rename failed');
    } finally {
      setRenameSaving(false);
    }
  };

  // --- delete / clear -----------------------------------------------------

  const openConfirm = (conv: Conversation, kind: 'delete' | 'clear') => {
    setConfirmFor(conv);
    setConfirmKind(kind);
    setConfirmError(null);
    setConfirmSaving(false);
  };

  const closeConfirm = () => {
    if (confirmSaving) return;
    setConfirmFor(null);
    setConfirmError(null);
  };

  const submitConfirm = async () => {
    if (!confirmFor) return;
    const id = confirmFor.id;
    setConfirmSaving(true);
    setConfirmError(null);

    try {
      const path =
        confirmKind === 'delete'
          ? `/api/ai/conversations/${id}`
          : `/api/ai/conversations/${id}/messages`;
      const { response, data } = await chatApi(path, { method: 'DELETE' });
      if (!response.ok) throw new Error(apiError(response, data, 'Delete failed'));

      if (confirmKind === 'delete') {
        // Drop it from the sidebar and, if it was open, from the thread too —
        // leaving a deleted thread on screen is the stale-state bug users hit.
        setConversations((prev) => prev.filter((c) => c.id !== id));
        if (currentConversation?.id === id) {
          threadSeq.current += 1;
          setCurrentConversation(null);
          setMessages([]);
          setThreadState('idle');
          setThreadError(null);
        }
        toast.success('Conversation deleted');
      } else {
        threadSeq.current += 1;
        setMessages([]);
        setThreadState('idle');
        setThreadError(null);
        setConversations((prev) =>
          prev.map((c) => (c.id === id ? { ...c, message_count: 0 } : c))
        );
        setCurrentConversation((prev) => (prev && prev.id === id ? { ...prev, message_count: 0 } : prev));
        toast.success('Conversation cleared');
      }
      setConfirmFor(null);
    } catch (error) {
      setConfirmError(error instanceof Error ? error.message : 'Delete failed');
    } finally {
      setConfirmSaving(false);
    }
  };

  // --- export -------------------------------------------------------------

  const handleExport = () => {
    if (!currentConversation || messages.length === 0) {
      toast.error('There is no conversation to export yet');
      return;
    }
    const title = currentConversation.title || 'Untitled conversation';
    const lines: string[] = [`# ${title}`, '', `Exported ${new Date().toLocaleString()}`, ''];
    messages.forEach((m) => {
      lines.push(`## ${m.role === 'user' ? 'You' : 'AyuCare AI'} — ${formatDate(m.created_at)}`);
      lines.push('');
      lines.push(m.content);
      lines.push('');
    });

    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `${title.replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '-').slice(0, 60) || 'conversation'}.md`;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    URL.revokeObjectURL(url);
    toast.success('Conversation exported');
  };

  // --- send ---------------------------------------------------------------

  const handleSendMessage = async (data: { message?: unknown }) => {
    // Never call .trim() on a value that may be undefined: coerce first,
    // validate on the trimmed text, and send the original (untrimmed) text
    // so long pasted prompts are submitted exactly as typed.
    const userMessage = asText(data?.message);
    if (!userMessage.trim() || isStreaming) return;

    reset();

    // Add user message immediately
    const tempUserMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: userMessage,
      content_type: 'text',
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUserMessage]);

    const openConversation = currentConversation;
    const knownId =
      openConversation && openConversation.id > 0 ? openConversation.id : undefined;

    if (!openConversation) {
      setCurrentConversation({
        id: 0,
        title: 'New Conversation',
        status: 'active',
        language: 'en',
        message_count: 0,
        created_at: new Date().toISOString(),
      });
    }

    setIsStreaming(true);

    try {
      const { response, data: payload } = await chatApi('/api/ai/chat', {
        method: 'POST',
        body: JSON.stringify({
          message: userMessage,
          conversation_id: knownId,
          stream: false,
        }),
      });
      if (!response.ok) {
        throw new Error(
          payload?.message || payload?.detail || payload?.error || 'Chat request failed'
        );
      }

      // Malformed API responses must not crash the chat: every field is
      // validated/coerced before it reaches the message list.
      const apiMessage =
        payload?.message && typeof payload.message === 'object' && !Array.isArray(payload.message)
          ? payload.message
          : {};
      const assistantMessage: Message = {
        id: typeof apiMessage.id === 'number' ? apiMessage.id : Date.now(),
        role: 'assistant',
        content: asText(apiMessage.content),
        content_type:
          apiMessage.content_type === 'structured' ||
          apiMessage.content_type === 'tool_call' ||
          apiMessage.content_type === 'tool_result'
            ? apiMessage.content_type
            : 'text',
        structured_data:
          apiMessage.structured_data && typeof apiMessage.structured_data === 'object'
            ? apiMessage.structured_data
            : undefined,
        safety_alerts: normalizeAlerts(payload?.safety ?? apiMessage.safety_alerts),
        tokens_used:
          typeof apiMessage.tokens_used === 'number' ? apiMessage.tokens_used : undefined,
        created_at: asText(apiMessage.created_at) || new Date().toISOString(),
      };
      setMessages(prev => [...prev, assistantMessage]);

      const serverConversationId = typeof payload?.conversation_id === 'number'
        ? payload.conversation_id
        : undefined;

      if (knownId) {
        // Existing thread: keep the row's counter honest without a refetch.
        setConversations((prev) =>
          prev.map((c) => (c.id === knownId ? { ...c, message_count: c.message_count + 2 } : c))
        );
        setCurrentConversation((prev) =>
          prev ? { ...prev, message_count: prev.message_count + 2 } : prev
        );
      } else if (serverConversationId) {
        // First message of a new thread: the server created the conversation
        // and owns its title, so re-read the list instead of inventing a
        // title locally (a locally invented title never survived a reload).
        try {
          const list = await loadConversationList();
          setConversations(list);
          const created = list.find((c) => c.id === serverConversationId);
          if (created) setCurrentConversation(created);
        } catch {
          setCurrentConversation({
            id: serverConversationId,
            title: userMessage.length > 40 ? `${userMessage.slice(0, 40)}…` : userMessage,
            status: 'active',
            language: 'en',
            message_count: 2,
            created_at: new Date().toISOString(),
          });
          setConversations((prev) => [
            {
              id: serverConversationId,
              title: userMessage.length > 40 ? `${userMessage.slice(0, 40)}…` : userMessage,
              status: 'active',
              language: 'en',
              message_count: 2,
              created_at: new Date().toISOString(),
            },
            ...prev.filter((c) => c.id !== serverConversationId),
          ]);
        }
      }
    } catch (error) {
      // The optimistic user bubble would otherwise sit there forever with no
      // reply and no explanation: surface the failure and roll it back.
      setMessages(prev => prev.filter((m) => m.id !== tempUserMessage.id));
      toast.error(error instanceof Error ? error.message : 'Failed to send message');
      // A draft we opened for this attempt never became a real conversation,
      // so put the thread back the way the user found it.
      if (!knownId) {
        setCurrentConversation((prev) => (prev && prev.id === 0 ? null : prev));
      }
    } finally {
      setIsStreaming(false);
    }
  };

  const handleQuickAction = (action: string) => {
    const text = asText(action);
    if (!text) return;
    setValue('message', text);
    handleSubmit(handleSendMessage)({ message: text } as any);
  };

  // --- copy ---------------------------------------------------------------

  const handleCopy = async (message: Message) => {
    try {
      await navigator.clipboard.writeText(message.content);
      toast.success('Copied to clipboard');
    } catch {
      toast.error('Could not copy — your browser blocked clipboard access');
    }
  };

  // --- views --------------------------------------------------------------

  const renderWelcomeState = () => (
    <div className="max-w-2xl mx-auto text-center py-12">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="space-y-6"
      >
        <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center mx-auto">
          <Sparkles className="w-10 h-10 text-white" />
        </div>
        <h2 className="font-display text-2xl font-bold text-sage-900">How can I help you today?</h2>
        <p className="text-sage-600">I'm your Ayurvedic wellness assistant. Ask me about symptoms, dosha, herbs, diet, or daily routines.</p>

        <div className="grid sm:grid-cols-2 gap-3 max-w-md mx-auto" data-testid="suggested-prompts">
          {suggestions.map((suggestion, i) => (
            <motion.button
              key={suggestion.id}
              onClick={() => handleQuickAction(suggestion.text)}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05 * i }}
              className="p-4 rounded-xl border border-sage-200 bg-card hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950 hover:border-ayurveda-200 dark:hover:border-ayurveda-900 transition-all text-left focus-visible:outline-none"
            >
              <p className="text-sm font-medium text-sage-900">{suggestion.text}</p>
            </motion.button>
          ))}
          {suggestions.length === 0 && quickActions.map((action) => (
            <motion.button
              key={action.label}
              onClick={() => handleQuickAction(action.action)}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="p-4 rounded-xl border border-sage-200 bg-card hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950 hover:border-ayurveda-200 dark:hover:border-ayurveda-900 transition-all text-left focus-visible:outline-none"
            >
              <action.icon className="w-5 h-5 text-ayurveda-600 dark:text-ayurveda-400 mb-2" />
              <p className="text-sm font-medium text-sage-900">{action.label}</p>
            </motion.button>
          ))}
        </div>

        <Button variant="secondary" onClick={() => navigate('/assessment')}>
          <ClipboardList className="w-4 h-4" />
          Or take the guided assessment
        </Button>

        <div className="pt-4 border-t border-sage-100">
          <p className="text-xs text-sage-500 max-w-md mx-auto">
            <Shield className="w-3 h-3 inline mr-1" />
            <strong>Safety First:</strong> I cannot diagnose medical conditions or prescribe treatments. For emergencies, please contact healthcare services immediately.
          </p>
        </div>
      </motion.div>
    </div>
  );

  const renderNoConversation = () => (
    <div className="max-w-2xl mx-auto text-center py-12">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="space-y-6"
      >
        <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center mx-auto">
          <Sparkles className="w-10 h-10 text-white" />
        </div>
        <h2 className="font-display text-2xl font-bold text-sage-900">Welcome to AyuCare AI</h2>
        <p className="text-sage-600">Start a new conversation to begin your wellness journey</p>
        <Button size="lg" onClick={handleNewConversation}>
          <Sparkles className="w-5 h-5 mr-2" />
          New Conversation
        </Button>

        {suggestions.length > 0 && (
          <div className="pt-2" data-testid="suggested-prompts">
            <p className="text-xs font-medium text-sage-500 uppercase tracking-wider mb-3">
              Try asking
            </p>
            <div className="flex flex-wrap justify-center gap-2">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion.id}
                  onClick={() => handleQuickAction(suggestion.text)}
                  className="px-3 py-2 rounded-full text-sm bg-card border border-sage-200 text-sage-700 hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950 hover:border-ayurveda-200 dark:hover:border-ayurveda-900 transition"
                >
                  {suggestion.text}
                </button>
              ))}
            </div>
          </div>
        )}
      </motion.div>
    </div>
  );

  const renderThreadLoading = () => (
    <div className="max-w-2xl mx-auto text-center py-16" role="status" aria-live="polite">
      <Loader2 className="w-8 h-8 animate-spin text-ayurveda-500 mx-auto mb-3" />
      <p className="text-sm text-sage-600">Loading conversation…</p>
    </div>
  );

  const renderThreadError = () => (
    <div className="max-w-2xl mx-auto text-center py-16" role="alert">
      <AlertCircle className="w-10 h-10 text-red-500 mx-auto mb-3" />
      <h3 className="font-semibold text-sage-900 mb-1">Could not load this conversation</h3>
      <p className="text-sm text-sage-600 mb-4">{threadError}</p>
      <div className="flex items-center justify-center gap-3">
        <Button variant="secondary" size="sm" onClick={retryThread}>
          <RotateCcw className="w-4 h-4" />
          Try again
        </Button>
        <Button variant="ghost" size="sm" onClick={handleNewConversation}>
          Start a new chat
        </Button>
      </div>
    </div>
  );

  const renderMessages = () => (
    <AnimatePresence mode="popLayout">
      {messages.map((message) => (
        <motion.div
          key={message.id}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          className={`group flex gap-3 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
        >
          {/* Avatar */}
          <div className="flex-shrink-0">
            <Avatar
              size="sm"
              fallback={message.role === 'user' ? 'U' : 'AI'}
              src={message.role === 'user' ? user?.avatar : undefined}
            />
          </div>

          {/* Message Bubble */}
          <div className={`flex-1 max-w-[70%] ${message.role === 'user' ? 'text-right' : ''}`}>
            <div className={`rounded-2xl px-4 py-3 ${message.role === 'user' ? 'bg-ayurveda-600 text-white dark:bg-sage-100 dark:text-sage-900' : 'bg-card border border-sage-200 text-sage-900'}`}>
              {message.is_streaming ? (
                <div className="flex items-center gap-2 text-sm">
                  <span className="relative h-2 w-2 bg-current animate-pulse rounded-full" />
                  <span className="relative h-2 w-2 bg-current animate-pulse rounded-full" style={{ animationDelay: '150ms' }} />
                  <span className="relative h-2 w-2 bg-current animate-pulse rounded-full" style={{ animationDelay: '300ms' }} />
                </div>
              ) : message.content_type === 'structured' && message.structured_data ? (
                <div className="space-y-3">
                  {Array.isArray(message.structured_data.symptoms) && message.structured_data.symptoms.length > 0 && (
                    <div>
                      <p className="font-medium mb-2">Recognized Symptoms:</p>
                      <div className="flex flex-wrap gap-1">
                        {message.structured_data.symptoms.map((s: any, i: number) => (
                          <Badge key={i} variant="secondary" size="sm">{asText(s?.name)}</Badge>
                        ))}
                      </div>
                    </div>
                  )}
                  {Array.isArray(message.structured_data.recommendations) && message.structured_data.recommendations.length > 0 && (
                    <div>
                      <p className="font-medium mb-2">Recommendations:</p>
                      <div className="space-y-1">
                        {message.structured_data.recommendations.map((r: any, i: number) => (
                          <Badge key={i} variant="outline" size="sm" className="w-full text-left justify-start">{asText(r?.title)}</Badge>
                        ))}
                      </div>
                    </div>
                  )}
                  {Array.isArray(message.structured_data.followup_questions) && message.structured_data.followup_questions.length > 0 && (
                    <div>
                      <p className="font-medium mb-2">Follow-up Questions:</p>
                      <div className="space-y-1">
                        {message.structured_data.followup_questions.map((q: any, i: number) => {
                          const question = asText(q);
                          if (!question) return null;
                          return (
                            <button key={i} onClick={() => handleQuickAction(question)} className="w-full text-left p-2 rounded-lg bg-sage-50 hover:bg-sage-100 text-sm text-sage-700">
                              {question}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <AssistantBody content={message.content} onPick={handleQuickAction} />
              )}

              {/* Safety Alerts */}
              {(() => {
                const alerts = normalizeAlerts(message.safety_alerts).slice(0, 2);
                if (alerts.length === 0) return null;
                return (
                  <div className={`mt-3 pt-3 border-t ${message.role === 'user' ? 'border-white/30' : 'border-sage-200'}`}>
                    {alerts.map((alert: any, i: number) => {
                      const level = asText(alert.level);
                      const tone =
                        level === 'emergency'
                          ? 'bg-red-50 dark:bg-red-950 border-red-200 dark:border-red-900 text-red-900 dark:text-red-200'
                          : level === 'critical'
                            ? 'bg-amber-50 dark:bg-amber-950 border-amber-200 dark:border-amber-900 text-amber-900 dark:text-amber-200'
                            : 'bg-sage-100 border-sage-200 text-sage-800';
                      return (
                        <div key={i} className={`p-2 rounded-lg border text-xs mb-1 ${tone}`}>
                          <div className="flex items-start gap-1">
                            <AlertCircle className="w-3 h-3 mt-0.5 flex-shrink-0" />
                            <span>
                              {asText(alert.title)}: {asText(alert.message)}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                );
              })()}

              {/* Message Actions — `group` lives on the row so these are
                  reachable on hover AND by keyboard (focus-within). */}
              <div className="flex items-center justify-end gap-1 mt-2 opacity-100 md:opacity-0 md:group-hover:opacity-100 md:focus-within:opacity-100 transition-opacity">
                {message.role === 'assistant' && (
                  <button
                    type="button"
                    onClick={() => handleCopy(message)}
                    className="p-1 text-sage-400 hover:text-ayurveda-600 dark:hover:text-ayurveda-400 rounded focus-visible:outline-none"
                    title="Copy reply"
                    aria-label="Copy reply to clipboard"
                  >
                    <Copy className="w-4 h-4" />
                  </button>
                )}
                <span className="text-xs text-sage-400">{formatTime(message.created_at)}</span>
              </div>
            </div>
          </div>
        </motion.div>
      ))}
    </AnimatePresence>
  );

  const renderMessagesArea = () => {
    if (threadState === 'loading') return renderThreadLoading();
    if (threadState === 'error') return renderThreadError();
    if (messages.length > 0) return renderMessages();
    if (currentConversation) return renderWelcomeState();
    return renderNoConversation();
  };

  // --- sidebar ------------------------------------------------------------

  const renderConversationList = () => {
    if (listState === 'loading') {
      return (
        <div className="space-y-2" role="status" aria-live="polite">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-14 rounded-xl bg-sage-100 animate-pulse" />
          ))}
          <p className="sr-only">Loading conversations</p>
        </div>
      );
    }
    if (listState === 'error') {
      return (
        <div className="text-center py-8 px-2" role="alert">
          <AlertCircle className="w-8 h-8 mx-auto mb-2 text-red-400" />
          <p className="text-sm text-sage-700">{listError}</p>
          <Button variant="secondary" size="sm" className="mt-3" onClick={fetchConversations}>
            <RotateCcw className="w-4 h-4" />
            Retry
          </Button>
        </div>
      );
    }
    if (conversations.length === 0) {
      return (
        <div className="text-center py-8 text-sage-500">
          <Sparkles className="w-12 h-12 mx-auto mb-3 text-sage-200" />
          <p className="text-sm">No conversations yet</p>
          <p className="text-xs text-sage-400 mt-1">Start a new chat to begin</p>
        </div>
      );
    }

    return conversations.map((conv) => {
      const isActive = currentConversation?.id === conv.id;
      return (
        <div key={conv.id} className="relative">
          <motion.button
            onClick={() => handleSelectConversation(conv)}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            aria-current={isActive ? 'true' : undefined}
            className={`w-full text-left p-3 pr-9 rounded-xl transition-all ${
              isActive
                ? 'bg-ayurveda-50 dark:bg-ayurveda-900 border border-ayurveda-200 dark:border-transparent'
                : 'hover:bg-sage-100 border border-transparent'
            }`}
          >
            <div className="flex items-start gap-2">
              <div className="flex-1 min-w-0">
                <p className={`font-medium text-sm truncate ${isActive ? 'text-ayurveda-700 dark:text-ayurveda-300' : 'text-sage-900'}`}>
                  {conv.title || 'Untitled conversation'}
                </p>
                <p className="text-xs text-sage-500 mt-1 flex items-center gap-1">
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${conv.status === 'active' ? 'bg-green-500' : 'bg-sage-400'}`}
                    aria-hidden="true"
                  />
                  {conv.message_count} {conv.message_count === 1 ? 'message' : 'messages'}
                </p>
              </div>
            </div>
          </motion.button>
          {/* Sibling of the row button: a button inside a button is
              invalid DOM and its click bubbled into "select". */}
          <div className="absolute right-2 top-2.5">
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button
                  type="button"
                  aria-label={`Options for ${conv.title || 'untitled conversation'}`}
                  className="p-1 text-sage-400 hover:text-sage-600 rounded hover:bg-sage-200"
                >
                  <MoreVertical className="w-4 h-4" />
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem onClick={() => handleSelectConversation(conv)}>
                  Open
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => openRename(conv)}>
                  <Pencil className="w-4 h-4" />
                  Rename
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => openConfirm(conv, 'clear')} disabled={conv.message_count === 0}>
                  <Trash2 className="w-4 h-4" />
                  Clear messages
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => openConfirm(conv, 'delete')}
                  className="text-red-600 focus:text-red-600 dark:focus:text-red-400 dark:text-red-400"
                >
                  <Trash2 className="w-4 h-4" />
                  Delete
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      );
    });
  };

  // --- dialogs ------------------------------------------------------------

  const renameDialog = (
    <Modal
      isOpen={renameFor !== null}
      onClose={closeRename}
      title="Rename conversation"
      description="The new name appears in the sidebar and the chat header."
      size="sm"
      initialFocusRef={renameInputRef}
    >
      <form onSubmit={submitRename}>
        <label htmlFor="conversation-title" className="label">
          Conversation name
        </label>
        <input
          id="conversation-title"
          ref={renameInputRef}
          className="input"
          value={renameValue}
          onChange={(e) => {
            setRenameValue(e.target.value);
            if (renameError) setRenameError(null);
          }}
          maxLength={500}
          disabled={renameSaving}
          aria-invalid={renameError ? 'true' : 'false'}
          aria-describedby={renameError ? 'rename-error' : undefined}
          autoComplete="off"
        />
        {renameError && (
          <p id="rename-error" role="alert" className="mt-1.5 text-sm text-red-600 dark:text-red-400">
            {renameError}
          </p>
        )}
        <div className="flex justify-end gap-3 mt-5">
          <Button type="button" variant="secondary" onClick={closeRename} disabled={renameSaving}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" loading={renameSaving} disabled={renameSaving}>
            {renameSaving ? 'Saving…' : 'Save name'}
          </Button>
        </div>
      </form>
    </Modal>
  );

  const confirmDialog = (
    <Modal
      isOpen={confirmFor !== null}
      onClose={closeConfirm}
      title={confirmKind === 'delete' ? 'Delete conversation?' : 'Clear all messages?'}
      description={
        confirmKind === 'delete'
          ? `"${confirmFor?.title || 'Untitled conversation'}" and every message in it will be permanently removed. This cannot be undone.`
          : `Every message in "${confirmFor?.title || 'Untitled conversation'}" will be removed. The conversation itself stays in your sidebar.`
      }
      size="sm"
    >
      {confirmError && (
        <p role="alert" className="mb-4 p-3 rounded-lg bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-900 text-sm text-red-800 dark:text-red-200">
          {confirmError}
        </p>
      )}
      <div className="flex justify-end gap-3">
        <Button type="button" variant="secondary" onClick={closeConfirm} disabled={confirmSaving}>
          Cancel
        </Button>
        <Button
          type="button"
          variant="primary"
          className="bg-red-600 hover:bg-red-700 shadow-none ring-red-500"
          onClick={submitConfirm}
          loading={confirmSaving}
          disabled={confirmSaving}
        >
          {confirmSaving
            ? 'Working…'
            : confirmKind === 'delete'
              ? 'Delete conversation'
              : 'Clear messages'}
        </Button>
      </div>
    </Modal>
  );

  // --- page ---------------------------------------------------------------

  const threadTitle = currentConversation
    ? currentConversation.title || 'Untitled conversation'
    : 'AyuCare AI';
  const threadSubtitle = currentConversation
    ? `${currentConversation.message_count} ${currentConversation.message_count === 1 ? 'message' : 'messages'}`
    : 'Start a conversation';

  return (
    // Height must leave room for the layout's sticky 4rem header + main
    // padding (p-4 mobile / p-6 desktop). A bare `h-screen` here made the
    // document 112px taller than the viewport, so `scrollIntoView` on the
    // message list scrolled the page and slid this header underneath the
    // app header (z-30 > z-20) — its Rename/Export/Clear/Delete buttons
    // then became impossible to click.
    <div className="h-[calc(100vh_-_6rem)] lg:h-[calc(100vh_-_7rem)] bg-sage-50 flex overflow-hidden">
      {/* Sidebar */}
      <aside
        className={`fixed lg:relative left-0 top-0 z-40 h-full w-80 bg-sidebar border-r border-sage-200 transform transition-transform duration-300 lg:translate-x-0 ${showSidebar ? 'translate-x-0' : '-translate-x-full'}`}
        aria-label="Conversation history"
      >
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="p-4 border-b border-sage-100 dark:border-sage-200 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 dark:bg-none dark:bg-ayurveda-600 flex items-center justify-center">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <span className="font-display font-bold text-xl text-sage-900">AyuCare AI</span>
            </div>
            <button
              type="button"
              className="lg:hidden p-2 text-sage-500 rounded-lg hover:bg-sage-100"
              onClick={() => setShowSidebar(false)}
              aria-label="Close conversation sidebar"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* New Conversation */}
          <div className="p-4 border-b border-sage-100">
            <Button variant="primary" size="sm" className="w-full" onClick={handleNewConversation}>
              <Sparkles className="w-4 h-4 mr-2" />
              New Chat
            </Button>
          </div>

          {/* Conversations List */}
          <div className="flex-1 overflow-y-auto p-3 space-y-1">
            {renderConversationList()}
          </div>

          {/* Quick Actions */}
          <div className="p-4 border-t border-sage-100">
            <p className="text-xs font-medium text-sage-500 uppercase tracking-wider mb-3">Quick Actions</p>
            <div className="grid grid-cols-2 gap-2">
              {(suggestions.length > 0
                ? suggestions.slice(0, 4).map((s) => ({ label: s.text, action: s.text, icon: ClipboardList }))
                : quickActions.slice(0, 4)
              ).map((action) => (
                <button
                  key={action.label}
                  onClick={() => handleQuickAction(action.action)}
                  className="p-2 rounded-lg border border-sage-200 hover:bg-ayurveda-50 dark:hover:bg-ayurveda-950 hover:border-ayurveda-200 dark:hover:border-ayurveda-900 transition-all text-left"
                >
                  <action.icon className="w-4 h-4 text-ayurveda-600 dark:text-ayurveda-400 mb-1" />
                  <p className="text-xs text-sage-600">{action.label}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile Sidebar Overlay */}
      {showSidebar && (
        <div className="fixed inset-0 z-30 bg-black/50 lg:hidden" onClick={() => setShowSidebar(false)} aria-hidden="true" />
      )}

      {/* Main Chat Area — `min-h-screen` here would make this column taller
          than the height-capped root above and push the composer out of view;
          the flex row already stretches it to the root's height. */}
      <div className="flex-1 lg:ml-80 flex flex-col h-full">
        {/* Chat Header */}
        <header className="bg-card border-b border-sage-100 sticky top-0 z-20">
          <div className="flex items-center justify-between h-16 px-4 lg:px-6">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                className="lg:hidden p-2 text-sage-500 rounded-lg hover:bg-sage-100"
                onClick={() => setShowSidebar(true)}
                aria-label="Open conversation sidebar"
              >
                <Sparkles className="w-5 h-5" />
              </button>
              <div className="min-w-0">
                <h2 className="font-semibold text-sage-900 truncate">{threadTitle}</h2>
                <p className="text-xs text-sage-500">{threadSubtitle}</p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button
                    type="button"
                    aria-label="Conversation actions"
                    className="p-2 text-sage-500 hover:text-sage-700 rounded-lg hover:bg-sage-100"
                  >
                    <MoreVertical className="w-5 h-5" />
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem
                    onClick={() => currentConversation && openRename(currentConversation)}
                    disabled={!currentConversation}
                  >
                    <Pencil className="w-4 h-4" />
                    Rename
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={handleExport} disabled={messages.length === 0}>
                    <Download className="w-4 h-4" />
                    Export chat
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={() => currentConversation && openConfirm(currentConversation, 'clear')}
                    disabled={!currentConversation || messages.length === 0}
                  >
                    <RotateCcw className="w-4 h-4" />
                    Clear messages
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem
                    onClick={() => currentConversation && currentConversation.id > 0 && openConfirm(currentConversation, 'delete')}
                    disabled={!currentConversation || currentConversation.id <= 0}
                    className="text-red-600 focus:text-red-600 dark:focus:text-red-400 dark:text-red-400"
                  >
                    <Trash2 className="w-4 h-4" />
                    Delete conversation
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </header>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto p-4 lg:p-6 space-y-6">
          {renderMessagesArea()}
          {isStreaming && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex items-center gap-2 text-sm text-sage-500 px-4"
              role="status"
              aria-live="polite"
            >
              <Loader2 className="w-4 h-4 animate-spin text-ayurveda-500" />
              <span>AI is typing...</span>
            </motion.div>
          )}

          {/* Scroll Anchor */}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="bg-card dark:bg-sage-50 border-t border-sage-100 dark:border-sage-200 p-4 lg:p-6">
          <form onSubmit={handleSubmit(handleSendMessage)} className="max-w-4xl mx-auto">
            <div className="flex items-end gap-3">
              <div className="relative flex-1">
                <label htmlFor="chat-message" className="sr-only">
                  Message
                </label>
                <textarea
                  id="chat-message"
                  {...messageField}
                  ref={(el) => {
                    setMessageFieldRef(el);
                    textareaRef.current = el;
                  }}
                  rows={1}
                  className="input resize-none min-h-[48px] max-h-[200px] pr-12"
                  placeholder="Ask about sleep, digestion, stress, your assessment…"
                  disabled={isStreaming}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSubmit(handleSendMessage)();
                    }
                  }}
                />
                {asText(watch('message')) && (
                  <button
                    type="button"
                    onClick={() => setValue('message', '')}
                    className="absolute right-3 bottom-3 p-1 text-sage-400 hover:text-sage-600 rounded"
                    aria-label="Clear message"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>

              <div className="flex items-center gap-2">
                <Button
                  type="submit"
                  variant="primary"
                  size="lg"
                  disabled={!asText(watch('message')).trim() || isStreaming}
                  loading={isStreaming}
                  aria-label="Send message"
                >
                  <Send className="w-5 h-5" />
                </Button>
              </div>
            </div>

            {/* Quick Prompt Chips */}
            <div className="mt-3 flex flex-wrap gap-2" data-testid="chat-chips">
              {(suggestions.length > 0
                ? suggestions.slice(0, 4)
                : quickActions.slice(0, 3).map((a) => ({ id: a.label, text: a.action, group: 'fallback' }))
              ).map((suggestion) => (
                <Button
                  key={suggestion.id}
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => handleQuickAction(suggestion.text)}
                >
                  {suggestion.text}
                </Button>
              ))}
            </div>

            {/* Safety Notice */}
            <p className="text-xs text-sage-500 text-center mt-3">
              <Shield className="w-3 h-3 inline mr-1" />
              Your conversations are private. AI responses are for wellness information only, not medical advice.
            </p>
          </form>
        </div>
      </div>

      {renameDialog}
      {confirmDialog}
    </div>
  );
}
