import { MathUtils } from 'three';

// Expression keys live on the GLB, independently of the body's action tracks.
// Synchronize secondary shapes across the skin, lash meshes and both eyes.
const moods = {
  Neutral: {},
  Smile: { Smile: .96, Squint: .31 },
  Frown: { Frown: .98, Squint: .19 },
  Angry: { Angry: .99, Squint: .49 },
  Surprise: { Surprise: .91, Wide: .64 },
  Smirk: { Smirk: 1, Squint: .29 },
  Concern: { Concern: .98, Wide: .35 },
  Focus: { Focus: .95, Squint: .87 }
};

export function createFace(model) {
  const parts = [];
  model.traverse(mesh => {
    if (mesh.morphTargetDictionary) {
      parts.push({ weights: mesh.morphTargetInfluences, keys: Object.entries(mesh.morphTargetDictionary) });
    }
  });
  const available = new Set(parts.flatMap(part => part.keys.map(([name]) => name)));
  const expressions = Object.keys(moods).filter(name => name === 'Neutral' || available.has(name));
  const values = {};
  let expression = 'Neutral', strength = 1, transitioning = false;
  let phase = 0, blinkStart = 2.17, nextGlance = .65, index = 0;
  const glances = [[-.28, .02, 1.66], [.07,.12,1.11], [.32,-.21,1.9], [-.08,.15,2.57], [.18,.04,1.16]];
  let dx = 0, dy = 0;

  function apply(weights) {
    for (const {weights: influences, keys} of parts) {
      for (const [key, slot] of keys) influences[slot] = weights[key] || 0;
    }
  }
  function reset() {
    expression = 'Neutral';
    strength = 1;
    transitioning = false;
    phase = dx = dy = index = 0;
    blinkStart = 2.17;
    nextGlance = .65;
    for (const name in values) values[name] = 0;
    apply(values);
  }

  return {
    expressions: expressions.length > 1 ? expressions : [],
    reset,
    set(name, amount) {
      expression = name;
      strength = amount;
      transitioning = true;
    },
    get changing() { return transitioning; },
    advance(dt, active, clip, time, seeking = false) {
      if (!parts.length) { transitioning = false; return; }
      if (seeking) {
        phase = time;
        nextGlance = .65;
        blinkStart = 2.17;
        dx = dy = index = 0;
      } else if (active) phase += dt;
      while (phase > nextGlance) {
        const [x, y, hold] = glances[index++ % glances.length];
        dx = x;
        dy = y;
        nextGlance += hold;
      }
      while (phase > blinkStart + .215) blinkStart += [3.78, 2.76, 4.54, 3.13][index % 4];
      const blink = MathUtils.smoothstep(phase-blinkStart,0,.068)
        - MathUtils.smoothstep(phase-blinkStart,.081,.214);
      // The gaze anticipates the neck turn, settling before the head returns.
      const lead = clip === 'Look around' ? .73 * Math.sin(time*2*Math.PI/5.2+.32) : 0;
      const gaze = MathUtils.clamp(dx + lead, -.9, .9);
      const automatic = expression === 'Neutral' && active;
      const targets = {
        Focus: automatic && (clip === 'Salute' || clip === 'Attention') ? .49 : 0,
        Concern: automatic && clip === 'Look around' ? .19 : 0,
        Squint: active ? .15+.09*Math.sin(phase*2.7) : 0,
        GlanceL: Math.max(0, gaze), GlanceR: Math.max(0,-gaze),
        GlanceUp: Math.max(0, dy), GlanceDown: Math.max(0,-dy)
      };
      const pulse = active ? .965+.035*Math.sin(phase*2.08) : 1;
      for (const [key, scale] of Object.entries(moods[expression])) {
        targets[key] = scale * strength * pulse;
      }
      transitioning = false;
      for (const name of available) {
        if (name === 'Blink') continue;
        const target = targets[name] || 0;
        const rate = name.startsWith('Glance') ? 30 : name === 'Squint' || name === 'Wide' ? 12 : 8;
        values[name] = seeking ? target : MathUtils.damp(values[name] || 0, target, rate, dt);
        if (Math.abs(values[name]-target) < .0008) values[name] = target;
        else transitioning = true;
      }
      apply({ ...values, Blink: blink, Squint: values.Squint*(1-blink), Wide: values.Wide*(1-blink) });
    }
  };
}
