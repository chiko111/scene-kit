import { createId, createScene, type PageSection, type WidgetOf, type WidgetType } from '@chiko111/scene-kit-core';

/** Placeholder art (https, so it validates); operators replace it with CDN uploads. */
const PLACEHOLDER = 'https://placehold.co';

const pad = (n: number) => String(n).padStart(2, '0');

function thisMonth(): { month: string; today: string; end: string } {
  const d = new Date();
  const month = `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
  const last = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
  return { month, today: `${month}-${pad(d.getDate())}`, end: `${month}-${pad(last)}` };
}

type Factories = { [T in WidgetType]: () => WidgetOf<T> };

const FACTORIES: Factories = {
  ticketCounter: () => ({
    type: 'ticketCounter',
    aspectRatio: 4.8,
    backgroundUri: null,
    background: 'surface',
    boxUri: null,
    guestText: 'Sign in to your account',
    userText: 'Your entries:',
    field: 'tickets',
    textColor: 'onSurface',
    numberColor: 'gold',
    loginAction: { type: 'navigate', route: 'Login' },
  }),
  calendar: () => {
    const { month } = thisMonth();
    return {
      type: 'calendar',
      title: 'Calendar',
      month,
      firstDay: 1,
      lastDay: 28,
      timeZone: 'Europe/Sofia',
      prizeText: '1 000 €',
      wonText: 'WON',
      watchText: 'View',
      todayText: 'Draw by 20:00',
      todayChip: 'TODAY',
      tomorrowText: 'Tomorrow',
      soonText: 'Soon',
      weekdayLabels: ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'],
      specialDays: [],
      colors: {
        background: null,
        board: 'surface',
        day: 'secondary',
        text: 'onSurface',
        muted: 'onSurface',
        accent: 'gold',
        today: 'white',
        onToday: 'danger',
      },
    };
  },
  drawVideos: () => {
    const { month, end } = thisMonth();
    return {
      type: 'drawVideos',
      videoUrlPattern: 'https://cdn.example.com/draws/{DD}{MM}{YYYY}.mp4',
      posterUri: null,
      startDate: `${month}-01`,
      endDate: end,
      timeZone: 'Europe/Sofia',
      releaseTime: { hour: 20, minute: 0 },
      labels: {
        drawFor: 'DRAW FOR',
        today: 'TODAY',
        pending: 'The draw will be available by {time}',
        future: 'The draw will be on {date} at {time}',
        backToToday: 'Back to today',
        weekdays: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
      },
      colors: { background: null, card: 'surface', text: 'onSurface', muted: 'onSurface', accent: 'gold', onAccent: 'black' },
    };
  },
  gameCarousel: () => ({
    type: 'gameCarousel',
    title: 'GAMES',
    backgroundUri: null,
    background: 'background',
    games: [1, 2, 3].map((n) => ({
      id: `game${n}`,
      name: `Game ${n}`,
      imageUri: `${PLACEHOLDER}/300x400.png?text=Game+${n}`,
      action: { type: 'openGame' as const, gameId: `game${n}` },
    })),
    playLabel: 'PLAY',
    ctaText: "Can't find your game?",
    ctaLabel: 'To the casino',
    ctaAction: { type: 'navigate', route: 'Casino' },
    colors: { text: 'onSurface', accent: 'gold', onAccent: 'black' },
  }),
  terms: () => ({
    type: 'terms',
    title: 'Terms and conditions',
    expandLabel: 'Show full terms',
    collapseLabel: 'Hide terms',
    previewBlocks: 3,
    blocks: [
      { kind: 'numbered', spans: [{ text: 'The promotion is for registered players.', bold: false }] },
      { kind: 'numbered', spans: [{ text: 'Ends: ', bold: false }, { text: 'at month end', bold: true }, { text: '.', bold: false }] },
      { kind: 'numbered', spans: [{ text: 'The organiser may change the terms.', bold: false }] },
    ],
    colors: { background: null, card: 'surface', text: 'onSurface', accent: 'gold' },
  }),
};

export const WIDGET_LABELS: Record<WidgetType, string> = {
  ticketCounter: 'Ticket counter',
  calendar: 'Campaign calendar',
  drawVideos: 'Daily draw videos',
  gameCarousel: 'Game carousel',
  terms: 'Terms & conditions',
};

export function createWidget<T extends WidgetType>(type: T): WidgetOf<T> {
  return FACTORIES[type]() as WidgetOf<T>;
}

export function createWidgetSection(type: WidgetType, taken: ReadonlySet<string>): PageSection {
  return { kind: 'widget', id: createId('sec', taken), widget: createWidget(type) };
}

export function createSceneSection(taken: ReadonlySet<string>, aspectRatio = 16 / 9): PageSection {
  return { kind: 'scene', id: createId('sec', taken), scene: createScene('Section', aspectRatio), mobileScene: null };
}
