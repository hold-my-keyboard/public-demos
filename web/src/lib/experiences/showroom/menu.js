// Everything the controls need to know, free of three.js so pages can prerender.

export const PANELS = {
  'door-left': { joint: 'Door.L', seconds: 1.5, name: 'driver’s door' },
  'door-right': { joint: 'Door.R', seconds: 1.5, name: 'passenger’s door' },
  'window-left': { joint: 'Window.L', seconds: 2.1, name: 'driver’s window', verbs: ['Lower', 'Raise'] },
  'window-right': { joint: 'Window.R', seconds: 2.1, name: 'passenger’s window', verbs: ['Lower', 'Raise'] },
  bonnet: { joint: 'Bonnet', seconds: 1.6, name: 'bonnet' },
  cover: { joint: 'Deck', seconds: 1.9, name: 'engine cover' },
  oil: { joint: 'Cap.L', seconds: .8, name: 'oil filler' },
  fuel: { joint: 'Cap.R', seconds: .8, name: 'fuel filler' },
  glovebox: { joint: 'Glovebox', seconds: .9, name: 'glovebox' }
};

// Buttons that work one or more panels together.
export const OPENERS = [
  { label: 'Doors', keys: ['door-left', 'door-right'] },
  { label: 'Windows', keys: ['window-left', 'window-right'] },
  { label: 'Bonnet', keys: ['bonnet'], view: 'Luggage' },
  { label: 'Engine cover', keys: ['cover'], view: 'Engine' },
  { label: 'Filler caps', keys: ['oil', 'fuel'] },
  { label: 'Glovebox', keys: ['glovebox'], view: 'Cockpit' }
];

// Bugatti quotes 125 mm of clearance at rest, then 65 mm front and 70 mm rear for top
// speed. The wing stands at 15 degrees in Handling, 2 at top speed, 55 as an air brake.
export const MODES = {
  Parked: { speed: 0, front: 125, rear: 125, lift: 0, tilt: 0, spoiler: 0 },
  Handling: { speed: 250, front: 90, rear: 90, lift: 1, tilt: 15, spoiler: 52 },
  'Top speed': { speed: 407, front: 65, rear: 70, lift: .10, tilt: 2, spoiler: 0 },
  'Air brake': { speed: 200, front: 90, rear: 90, lift: 1, tilt: 55, spoiler: 58, brake: true }
};

// Two paints and two leathers. `carbon` and `aluminium` are bare materials.
export const LIVERIES = [
  { name: 'Noir & Rouge', primary: '#0b0d12', secondary: '#b3080c', main: '#7d3f1b', dark: '#1b1817' },
  { name: 'Bleu de France', primary: '#070d1f', secondary: '#0b4fc4', main: '#c9b48f', dark: '#171a22' },
  { name: 'Pur Sang', primary: 'carbon', secondary: 'aluminium', main: '#53595f', dark: '#151515' },
  { name: 'Perle & Nuit', primary: '#141b30', secondary: '#e9e4d6', main: '#5b1420', dark: '#1d1516' },
  { name: 'Sang Noir', primary: 'carbon', secondary: '#07080a', main: '#c4470d', dark: '#141313' },
  { name: 'Ébène & Étoupe', primary: '#2a1a12', secondary: '#9b8d7c', main: '#b9773a', dark: '#3a2317' },
  { name: 'Argent', primary: '#23262b', secondary: '#a9adb3', main: '#8c1b1b', dark: '#181616' },
  { name: 'Blanc', primary: '#e8e8e4', secondary: '#e8e8e4', main: '#1e2b4d', dark: '#16181d' }
];

// The order in which the sixteen cylinders fire, as Bugatti published it.
export const FIRING = [1, 14, 9, 4, 7, 12, 15, 6, 13, 8, 3, 16, 11, 2, 5, 10];

export const VIEW_NAMES = ['Car', 'Side', 'Rear', 'Engine', 'Wheel', 'Cockpit', 'Luggage'];
export const MOOD_NAMES = ['Studio', 'Gallery', 'Dusk'];

export function hint(action, state) {
  const panel = PANELS[action];
  if (panel) return (panel.verbs ?? ['Open', 'Close'])[state.open[action] ? 1 : 0] + ' the ' + panel.name;
  return {
    wing: state.raised ? 'Lower the wing' : 'Raise the wing', start: state.running ? 'Stop the engine' : 'Start the engine',
    hazard: 'Hazard lights', steering: 'Turn the wheel', shifter: 'Pull the lever', wheel: 'Spin the wheels'
  }[action] ?? '';
}
