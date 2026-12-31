// A sixteen-cylinder engine note, synthesised. One loop holds a dozen crank cycles
// of exhaust pulses at a reference speed. Playback rate and filters follow the revs.
const REFERENCE = 1500;
const CYCLES = 12;

function pulses(context, seed) {
  const rate = context.sampleRate;
  const cycle = 120 / REFERENCE;                       // Two turns of the crank.
  const length = Math.round(rate * cycle * CYCLES);
  const buffer = context.createBuffer(1, length, rate);
  const out = buffer.getChannelData(0);
  let state = seed;
  const random = () => (state = (state * 16807) % 2147483647) / 2147483647;
  // Each cylinder breathes a little differently, and the two banks not alike.
  const strength = Array.from({ length: 16 }, (_, k) => (k % 2 ? .80 : 1) * (.86 + .28 * random()));
  for (let c = 0; c < CYCLES; c++) {
    for (let k = 0; k < 16; k++) {
      const start = (c + (k + .10 * (random() - .5)) / 16) * cycle * rate;
      const force = strength[k] * (.93 + .14 * random());
      const tail = Math.round(rate * .030);
      for (let i = 0; i < tail; i++) {
        const t = i / rate;
        const thump = Math.sin(2 * Math.PI * 92 * t) * Math.exp(-t * 105);
        const crack = Math.sin(2 * Math.PI * 310 * t + .6) * Math.exp(-t * 260) * .55;
        const rasp = (random() - .5) * Math.exp(-t * 420) * .55;
        out[(Math.floor(start) + i + length) % length] += force * (thump + crack + rasp);
      }
    }
  }
  let peak = 0;
  for (const value of out) peak = Math.max(peak, Math.abs(value));
  for (let i = 0; i < length; i++) out[i] /= peak;
  return buffer;
}

function hiss(context) {
  const buffer = context.createBuffer(1, context.sampleRate * 2, context.sampleRate);
  const out = buffer.getChannelData(0);
  for (let i = 0; i < out.length; i++) out[i] = Math.random() * 2 - 1;
  return buffer;
}

export function createVoice() {
  const context = new AudioContext();
  const master = context.createGain();
  master.gain.value = 0;
  const limiter = context.createDynamicsCompressor();
  master.connect(limiter).connect(context.destination);

  const loop = buffer => {
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.start();
    return source;
  };
  const filter = (type, frequency, q = 1, gain = 0) => {
    const node = context.createBiquadFilter();
    Object.assign(node, { type });
    node.frequency.value = frequency;
    node.Q.value = q;
    node.gain.value = gain;
    return node;
  };
  const gain = value => {
    const node = context.createGain();
    node.gain.value = value;
    return node;
  };

  const banks = [loop(pulses(context, 7)), loop(pulses(context, 1913))];
  const chest = filter('peaking', 110, .9, 7);
  const muffler = filter('lowpass', 420, .7);
  const body = gain(.8);
  for (const [i, bank] of banks.entries()) {
    const side = context.createStereoPanner();
    side.pan.value = i ? .35 : -.35;
    bank.connect(side).connect(muffler);
  }
  muffler.connect(chest).connect(body).connect(master);
  const air = loop(hiss(context));
  const intake = filter('bandpass', 900, .8);
  const rush = gain(0);
  air.connect(intake).connect(rush).connect(master);
  const whistle = filter('bandpass', 5200, 14);
  const spool = gain(0);
  air.connect(whistle).connect(spool).connect(master);

  return {
    // Revs per minute, and how hard the engine is pulling from 0 to 1.
    follow(rpm, load) {
      const now = context.currentTime;
      const glide = (parameter, value) => parameter.setTargetAtTime(value, now, .035);
      banks.forEach((bank, i) => glide(bank.playbackRate, rpm / REFERENCE * (i ? 1.0015 : 1)));
      glide(muffler.frequency, 240 + rpm * (.16 + .34 * load));
      glide(body.gain, .62 + .38 * load);
      glide(intake.frequency, 500 + rpm * .32);
      glide(rush.gain, .012 + .10 * load * rpm / 6400);
      glide(whistle.frequency, 2600 + rpm * .75);
      glide(spool.gain, .22 * load * (rpm / 6400) ** 2);
    },
    wake(volume) {
      context.resume();
      master.gain.setTargetAtTime(volume, context.currentTime, .09);
    },
    hush() { master.gain.setTargetAtTime(0, context.currentTime, .16); },
    dispose() { context.close(); }
  };
}
