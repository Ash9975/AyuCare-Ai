'use client';

import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Send, Mic, MicOff, Loader2, Sparkles, Shield, X,
  MoreVertical, Paperclip, Smile, ThumbsUp, ThumbsDown, Copy,
  AlertCircle, CheckCircle, Clock, Target, Brain, Leaf, Zap, Droplet, Flame,
  Utensils, Sun, ClipboardList
} from 'lucide-react';
import { useForm } from 'react-hook-form';
import { useAuth } from '../app/providers';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Avatar } from '../components/ui/Avatar';
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem } from '../components/ui/DropdownMenu';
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
  return {
    id: typeof c.id === 'number' ? c.id : 0,
    title: asText(c.title) || null,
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
          className="mt-1 text-xs font-semibold text-ayurveda-700 hover:text-ayurveda-800 underline underline-offset-2"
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
              className="px-3 py-1.5 rounded-full text-xs font-medium bg-ayurveda-50 text-ayurveda-800 border border-ayurveda-200 hover:bg-ayurveda-100 transition"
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
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [showSidebar, setShowSidebar] = useState(true);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const presetHandled = useRef(false);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    setValue,
    formState: { errors },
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
  }, []);

  /**
   * Context-aware suggested prompts from the backend. These are real texts to
   * send to the model — nothing here is answered locally. If the endpoint
   * fails the chat still works, just without chips.
   */
  const fetchSuggestions = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/ai/suggestions', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      const data = await res.json();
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

  const fetchConversations = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/ai/conversations?limit=20', {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('Failed to load conversations');
      const data = await res.json();
      const list: unknown[] = Array.isArray(data?.conversations)
        ? data.conversations
        : [];
      setConversations(
        list
          .map(normalizeConversation)
          .filter((c): c is Conversation => c !== null)
      );
    } catch (error) {
      console.error('Failed to fetch conversations:', error);
    }
  };

  const handleNewConversation = async () => {
    // Local placeholder (id 0 = not yet persisted); the backend creates the
    // real conversation on the first message and we swap in its id then.
    const newConv: Conversation = {
      id: 0,
      title: 'New Conversation',
      status: 'active',
      language: 'en',
      message_count: 0,
      created_at: new Date().toISOString(),
    };
    setCurrentConversation(newConv);
    setMessages([]);
  };

  const handleSelectConversation = async (conv: Conversation) => {
    setCurrentConversation(conv);
    try {
      const token = localStorage.getItem('access_token');
      const res = await fetch(`/api/ai/conversations/${conv.id}?messages=true`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('Failed to load messages');
      const data = await res.json();
      const list: unknown[] = Array.isArray(data?.conversation?.messages)
        ? data.conversation.messages
        : [];
      setMessages(
        list
          .map(normalizeMessage)
          .filter((m): m is Message => m !== null)
      );
    } catch (error) {
      console.error('Failed to load conversation messages:', error);
      setMessages([]);
    }
  };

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

    // If no conversation is selected yet, create the local placeholder here.
    // Do NOT call handleNewConversation(): it also clears the message list
    // (correct for the "New chat" button), which would wipe the user bubble we
    // just appended above -- the reply then arrived with no question visible.
    if (!currentConversation) {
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
      const token = localStorage.getItem('access_token');
      const res = await fetch('/api/ai/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message: userMessage,
          conversation_id:
            currentConversation && currentConversation.id > 0 ? currentConversation.id : undefined,
          stream: false,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.message || data.detail || 'Chat request failed');

      // Malformed API responses must not crash the chat: every field is
      // validated/coerced before it reaches the message list.
      const apiMessage =
        data?.message && typeof data.message === 'object' && !Array.isArray(data.message)
          ? data.message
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
        safety_alerts: normalizeAlerts(data?.safety ?? apiMessage.safety_alerts),
        tokens_used:
          typeof apiMessage.tokens_used === 'number' ? apiMessage.tokens_used : undefined,
        created_at: asText(apiMessage.created_at) || new Date().toISOString(),
      };
      setMessages(prev => [...prev, assistantMessage]);

      // First message of a new conversation: swap the local placeholder for
      // the persisted conversation returned by the API.
      if (typeof data.conversation_id === 'number' && (!currentConversation || currentConversation.id <= 0)) {
        const persisted: Conversation = {
          id: data.conversation_id,
          title: userMessage.length > 40 ? `${userMessage.slice(0, 40)}…` : userMessage,
          status: 'active',
          language: 'en',
          message_count: 2,
          created_at: new Date().toISOString(),
        };
        setCurrentConversation(persisted);
        setConversations(prev => [persisted, ...prev]);
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to send message');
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

  // Helper function to render welcome state
  const renderWelcomeState = () => (
    <div className="max-w-2xl mx-auto text-center py-12">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="space-y-6"
      >
        <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 flex items-center justify-center mx-auto">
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
              className="p-4 rounded-xl border border-sage-200 bg-white hover:bg-ayurveda-50 hover:border-ayurveda-200 transition-all text-left"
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
              className="p-4 rounded-xl border border-sage-200 bg-white hover:bg-ayurveda-50 hover:border-ayurveda-200 transition-all text-left"
            >
              <action.icon className="w-5 h-5 text-ayurveda-600 mb-2" />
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
        <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 flex items-center justify-center mx-auto">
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
                  className="px-3 py-2 rounded-full text-sm bg-white border border-sage-200 text-sage-700 hover:bg-ayurveda-50 hover:border-ayurveda-200 transition"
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

  const renderMessages = () => (
    <AnimatePresence mode="popLayout">
      {messages.map((message, index) => (
        <motion.div
          key={message.id}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -20 }}
          className={`flex gap-3 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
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
            <div className={`rounded-2xl px-4 py-3 ${message.role === 'user' ? 'bg-ayurveda-500 text-white' : 'bg-white border border-sage-200 text-sage-900'}`}>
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
                            <button key={i} onClick={() => handleQuickAction(question)} className="w-full text-left p-2 rounded-lg bg-sage-50 hover:bg-sage-100 text-sm text-sage-700 text-left">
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
                <div className="mt-3 pt-3 border-t" style={{ borderColor: message.role === 'user' ? 'rgba(255,255,255,0.2)' : 'var(--sage-200)' }}>
                  {alerts.map((alert: any, i: number) => (
                    <div key={i} className="p-2 rounded-lg text-xs mb-1" style={{ backgroundColor: alert.level === 'emergency' ? 'var(--red-100)' : alert.level === 'critical' ? 'var(--amber-100)' : 'var(--sage-100)' }}>
                      <div className="flex items-center gap-1">
                        <AlertCircle className="w-3 h-3" style={{ color: alert.level === 'emergency' ? 'var(--red-600)' : alert.level === 'critical' ? 'var(--amber-600)' : 'var(--sage-600)' }} />
                        <span style={{ color: alert.level === 'emergency' ? 'var(--red-800)' : alert.level === 'critical' ? 'var(--amber-800)' : 'var(--sage-800)' }}>
                          {asText(alert.title)}: {asText(alert.message)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
                );
              })()}

              {/* Message Actions */}
              <div className="flex items-center justify-end gap-1 mt-2 opacity-0 group-hover:opacity-100 transition-opacity">
                {message.role === 'assistant' && (
                  <>
                    <button className="p-1 text-sage-400 hover:text-green-600 rounded" title="Helpful">
                      <ThumbsUp className="w-4 h-4" />
                    </button>
                    <button className="p-1 text-sage-400 hover:text-red-600 rounded" title="Not helpful">
                      <ThumbsDown className="w-4 h-4" />
                    </button>
                    <button className="p-1 text-sage-400 hover:text-sage-600 rounded" title="Copy">
                      <Copy className="w-4 h-4" />
                    </button>
                  </>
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
    if (currentConversation && messages.length === 0) {
      return renderWelcomeState();
    }
    if (!currentConversation && messages.length === 0) {
      return renderNoConversation();
    }
    if (currentConversation && messages.length > 0) {
      return renderMessages();
    }
    return null;
  };

  return (
    <div className="h-screen bg-sage-50 flex overflow-hidden">
      {/* Sidebar */}
      <aside className={`fixed lg:relative left-0 top-0 z-40 h-full w-80 bg-white border-r border-sage-200 transform transition-transform duration-300 lg:translate-x-0 ${showSidebar ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="p-4 border-b border-sage-100 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-ayurveda-500 to-ayurveda-700 flex items-center justify-center">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <span className="font-display font-bold text-xl text-sage-900">AyuCare AI</span>
            </div>
            <button className="lg:hidden p-2 text-sage-500" onClick={() => setShowSidebar(false)}>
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
            {conversations.length === 0 ? (
              <div className="text-center py-8 text-sage-500">
                <Sparkles className="w-12 h-12 mx-auto mb-3 text-sage-200" />
                <p className="text-sm">No conversations yet</p>
                <p className="text-xs text-sage-400 mt-1">Start a new chat to begin</p>
              </div>
            ) : (
              conversations.map((conv) => (
                <div key={conv.id} className="relative">
                  <motion.button
                    onClick={() => handleSelectConversation(conv)}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    className={`w-full text-left p-3 pr-9 rounded-xl transition-all ${
                      currentConversation?.id === conv.id
                        ? 'bg-ayurveda-50 border border-ayurveda-200'
                        : 'hover:bg-sage-50'
                    }`}
                  >
                    <div className="flex items-start gap-2">
                      <div className="flex-1 min-w-0">
                        <p className={`font-medium text-sm truncate ${currentConversation?.id === conv.id ? 'text-ayurveda-700' : 'text-sage-900'}`}>
                          {conv.title || 'Untitled Conversation'}
                        </p>
                        <p className="text-xs text-sage-500 mt-1 flex items-center gap-1">
                          <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: conv.status === 'active' ? 'var(--green-500)' : 'var(--sage-400)' }} />
                          {conv.message_count} messages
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
                          aria-label="Conversation options"
                          className="p-1 text-sage-400 hover:text-sage-600 rounded"
                        >
                          <MoreVertical className="w-4 h-4" />
                        </button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => handleSelectConversation(conv)}>Open</DropdownMenuItem>
                        <DropdownMenuItem onClick={() => toast('Renaming conversations is not available yet', { icon: '🚧' })}>Rename</DropdownMenuItem>
                        <DropdownMenuItem className="text-red-600" onClick={() => toast('Deleting conversations is not available yet', { icon: '🚧' })}>Delete</DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </div>
              ))
            )}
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
                  className="p-2 rounded-lg border border-sage-200 hover:bg-ayurveda-50 hover:border-ayurveda-200 transition-all text-left"
                >
                  <action.icon className="w-4 h-4 text-ayurveda-600 mb-1" />
                  <p className="text-xs text-sage-600">{action.label}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile Sidebar Overlay */}
      {showSidebar && (
        <div className="fixed inset-0 z-30 bg-black/50 lg:hidden" onClick={() => setShowSidebar(false)} />
      )}

      {/* Main Chat Area */}
      <div className="flex-1 lg:ml-80 flex flex-col min-h-screen">
        {/* Chat Header */}
        <header className="bg-white border-b border-sage-100 sticky top-0 z-20">
          <div className="flex items-center justify-between h-16 px-4 lg:px-6">
            <div className="flex items-center gap-3">
              <button className="lg:hidden p-2 text-sage-500" onClick={() => setShowSidebar(true)}>
                <Sparkles className="w-5 h-5" />
              </button>
              {currentConversation ? (
                <div>
                  <h2 className="font-semibold text-sage-900">{currentConversation.title}</h2>
                  <p className="text-xs text-sage-500">{currentConversation.message_count} messages</p>
                </div>
              ) : (
                <div>
                  <h2 className="font-semibold text-sage-900">AyuCare AI</h2>
                  <p className="text-xs text-sage-500">Start a conversation</p>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2">
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button className="p-2 text-sage-500 hover:text-sage-700 rounded-lg hover:bg-sage-100">
                    <MoreVertical className="w-5 h-5" />
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem onClick={() => toast('Clearing conversations is not available yet', { icon: '🚧' })}>Clear Conversation</DropdownMenuItem>
                  <DropdownMenuItem onClick={() => toast('Exporting chats is not available yet', { icon: '🚧' })}>Export Chat</DropdownMenuItem>
                  <DropdownMenuItem className="text-red-600" onClick={() => toast('Deleting conversations is not available yet', { icon: '🚧' })}>Delete Conversation</DropdownMenuItem>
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
            >
              <Loader2 className="w-4 h-4 animate-spin text-ayurveda-500" />
              <span>AI is typing...</span>
            </motion.div>
          )}

          {/* Scroll Anchor */}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="bg-white border-t border-sage-100 p-4 lg:p-6">
          <form onSubmit={handleSubmit(handleSendMessage)} className="max-w-4xl mx-auto">
            <div className="flex items-end gap-3">
              <div className="relative flex-1">
                <textarea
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
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="p-2"
                  aria-label="Attach file"
                >
                  <Paperclip className="w-5 h-5" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="p-2"
                  aria-label="Add emoji"
                >
                  <Smile className="w-5 h-5" />
                </Button>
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
    </div>
  );
}
