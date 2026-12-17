/* Original Web Audio sounds. Build each short sample once, on first use.
   Playback and music never drive the game clock or consume its random numbers. */
function officeGymAudio() {
  "use strict";
  const $ = id => document.getElementById(id);
  const key = "office.gym.audio.v1";
  const prefs = {effects:true, workout:false, music:false, vibration:false};
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    // Older versions shared one switch for the court and workouts.
    if (typeof saved?.effects === "boolean") prefs.workout = saved.effects;
    for (const name of Object.keys(prefs)) {
      if (typeof saved?.[name] === "boolean") prefs[name] = saved[name];
    }
  } catch { /* Private browsing may disallow storage. */ }
  const panel = $("gy-mixer");
  const quick = {effects:$("gy-audio"), workout:$("gy-music")};
  const retry = $("gy-retry");
  const Audio = window.AudioContext || window.webkitAudioContext;
  let ctx, effects, music, loop, view = "map", seed = 91;
  let confirmUntil = 0;
  const running = () => ctx?.state === "running";
  const enabled = () => view === "workout" ? prefs.workout : prefs.effects;
  const audible = () => running() && enabled() && !document.hidden;
  const nextSound = {shoe:0, claps:0, wind:0};
  const samples = new Map();
  function noise() {
    seed = (Math.imul(seed, 1664525) + 1013904223) | 0;
    return seed / 2147483648;
  }
  const rate = 24000, tau = 2 * Math.PI;

  function sample(id, duration, fill) {
    if (!samples.has(id)) {
      const buffer = ctx.createBuffer(1, Math.round(rate * duration), rate);
      fill(buffer.getChannelData(0));
      samples.set(id, buffer);
    }
    return samples.get(id);
  }
  function play(buffer, level, pitch = 1, delay = 0, repeat = false, pan = 0) {
    const source = ctx.createBufferSource(), gain = ctx.createGain();
    source.buffer = buffer;
    source.playbackRate.value = pitch;
    source.loop = repeat;
    gain.gain.value = level;
    source.connect(gain);
    if (pan && ctx.createStereoPanner) {
      const panner = ctx.createStereoPanner();
      panner.pan.value = pan;
      gain.connect(panner).connect(effects);
    } else gain.connect(repeat ? music : effects);
    source.start(ctx.currentTime + delay);
    return source;
  }
  // Short attack, decaying resonances and softer gym reflections. The ball
  // hitting the floor has a lower, duller sound than a paddle strike.
  function strike(kind, level, lane = 0, pitch = 1) {
    if (!audible()) return;
    const buffer = sample(kind, .32, data => {
      const floor = kind === "floor", soft = kind === "dink" || kind === "lob";
      const hard = kind === "drive" || kind === "smash";
      // Hollow plastic ring over a short, lower paddle knock. A dink loses
      // the sharp rim frequencies, while a smash adds a deeper body hit.
      const modes = floor ? [[310,.027,.48],[648,.021,.45],[1070,.014,.23],[1800,.006,.18]]
        : [[415,.021,.32],[853,.028,.45],[1133,.017,.33],[1702,.019,.23]];
      if (!floor && !soft) modes.push([2610,.009,.23],[3395,.007,.12]);
      if (hard) modes.push([2030,.030,.19],[3010,.024,.12]);
      if (kind === "smash") modes.push([284,.034,.43]);
      if (kind === "lob") modes.push([1220,.033,.24]);
      const attack = floor || soft ? .24 : hard ? .64 : .45;
      for (let i = 0; i < .18 * rate; i++) {
        const t = i / rate;
        let v = noise() * attack * Math.exp(-t/.003);
        for (const [hz, decay, gain] of modes) {
          v += gain * Math.sin(tau * (hz*t + .68*(1-Math.exp(-t/.008)))) * Math.exp(-t/decay);
        }
        data[i] = v * (1-Math.exp(-t/.00016));
      }
      for (const [ms, gain] of [[19,.085],[36,.073],[52,.043],[87,.038],[109,.029]]) {
        const shift = ms * rate / 1000;
        for (let i = data.length - 1; i >= shift; --i) data[i] += gain * data[i-shift];
      }
    });
    play(buffer, level, pitch + noise()*.029, 0, false, .44 * lane);
  }
  function movement(kind) {
    if (!audible()) return;
    const shoe = kind === "shoe", claps = kind === "claps";
    if (ctx.currentTime < nextSound[kind]) return;
    nextSound[kind] = ctx.currentTime + (shoe ? 2.6 : claps ? 1.5 : .25);
    const buffer = sample(kind, claps ? .76 : .115, data => {
      let phase = 0, wind = 0, pulse = 0;
      for (let i = 0; i < data.length; ++i) {
        const t = i / rate, n = noise(), envelope = Math.sin(Math.PI*i/data.length) ** 2;
        wind += .16 * (n - wind);
        if (claps) {
          pulse = noise() > .995 ? 1 : pulse * .993;
          data[i] = (n - wind) * pulse * envelope;
        } else if (shoe) {
          phase += tau * (1080 + 450*Math.sin(t*34) + 55*Math.sin(t*342)) / rate;
          data[i] = (Math.sin(phase) + .33*Math.sin(phase*2.04) + n*.25) * envelope;
        } else data[i] = wind * envelope;
      }
    });
    play(buffer, shoe ? .018 : claps ? .07 : .19, 1 + noise()*.06);
  }
  function pluck(data, offset, hz, gain) {
    for (let i = 0; i < .55*rate && i + offset < data.length; ++i) {
      const t = i / rate, phase = tau*hz*t;
      data[i+offset] += gain * (1-Math.exp(-t/.002)) * Math.exp(-t/.112) *
        (Math.sin(phase) + .31*Math.sin(2*phase)*Math.exp(-t/.05));
    }
  }
  function notes(frequencies, level = .078) {
    if (!audible()) return;
    const bell = sample("bell", .55, data => pluck(data, 0, 660, 1));
    frequencies.forEach((hz, i) => play(bell, level, hz/660, i*.094));
  }
  function buzz(ms) {
    if (prefs.vibration && !document.hidden) navigator.vibrate?.(ms);
  }
  function mix() {
    if (!ctx) return;
    effects.gain.setTargetAtTime(enabled() && !document.hidden ? 1 : 0, ctx.currentTime, .008);
    music.gain.setTargetAtTime(view === "court" ? .018 : .044, ctx.currentTime, .18);
    if (running() && prefs.music && !document.hidden && view !== "workout") {
      if (loop) return;
      const score = sample("theme", 8, data => {
        const tune = [659,0,784,880,0,784,0,587, 523,0,659,0,0,587,0,0,
                      494,0,587,784,0,659,0,587, 440,0,523,0,587,0,0,0];
        tune.forEach((hz,i) => {
          if (hz) pluck(data, i*rate/4, hz, .65);
          if (i%4 === 0) pluck(data, i*rate/4, [165,131,196,147][i>>3], 1);
        });
      });
      loop = play(score, 1, 1, 0, true);
    } else if (loop) {
      loop.stop();
      loop = null;
    }
  }
  function render() {
    for (const [name, btn] of Object.entries(quick)) {
      const blocked = Audio && prefs[name] && !running();
      btn.textContent = !Audio ? "No audio" : blocked ? "Retry sound" : prefs[name] ? "Sound on" : "Sound off";
      btn.title = blocked ? "Audio paused. Tap to retry" : "Toggle sound effects";
      btn.classList.toggle("gy-blocked", !!blocked);
      btn.setAttribute("aria-pressed", String(prefs[name] && running()));
      btn.disabled = !Audio;
    }
    retry.hidden = !Audio || running() || !(prefs.effects || prefs.music || prefs.workout);
  }
  function sync() {
    render();
    if (ctx && ctx.state !== "closed") mix();
    if (running() && confirmUntil) {
      const timely = performance.now() < confirmUntil;
      confirmUntil = 0;
      if (timely && view === "workout") notes([660]);
      else if (timely) strike("normal", .45);
    }
  }
  // A browser can leave resume() pending indefinitely. Trust the actual state
  // and skip missed shots rather than playing a backlog after an interruption.
  function unlock() {
    if (!Audio || document.hidden || running() || !(prefs.effects || prefs.music || prefs.workout)) return;
    try {
      if (!ctx || ctx.state === "closed") {
        const audio = new Audio({latencyHint:"interactive"});
        effects = audio.createGain();
        music = audio.createGain();
        music.gain.value = .044;
        effects.connect(audio.destination);
        music.connect(audio.destination);
        loop = null;
        ctx = audio;
        ctx.onstatechange = sync;
      }
      if (!running()) ctx.resume().catch(render);
    } catch { /* The retry control stays available if initialization fails. */ }
    sync();
  }
  function set(name, value) {
    prefs[name] = value;
    $("gy-" + name + "-switch").checked = value;
    try { localStorage.setItem(key, JSON.stringify(prefs)); } catch { /* Tab only. */ }
    if (value && (name === "effects" || (name === "workout" && view === "workout"))) {
      confirmUntil = performance.now() + 900;
    }
    unlock();
    sync();
    if (value && name === "vibration") buzz(18);
  }
  for (const name of Object.keys(prefs)) {
    const field = $("gy-" + name + "-switch");
    field.disabled = name === "vibration" ? !navigator.vibrate : !Audio;
    field.checked = !field.disabled && prefs[name];
    field.onchange = () => set(name, field.checked);
  }
  for (const [name, btn] of Object.entries(quick)) {
    btn.onclick = () => {
      // Honor the displayed action even if audio resumed just before click.
      if (btn.classList.contains("gy-blocked")) {
        confirmUntil = performance.now() + 900;
        unlock();
        sync();
      } else set(name, !prefs[name]);
    };
  }
  retry.onclick = unlock;
  $("gy-mix-open").onclick = () => panel.showModal();
  render();
  function gesture(event) {
    // A successful automatic resume must not turn a retry tap into a mute.
    const activating = event.type === "click" || event.key === " " || event.key === "Enter";
    if (activating && (event.target === retry || Object.values(quick).includes(event.target))) return;
    unlock();
  }
  document.addEventListener("click", gesture, true);
  document.addEventListener("keydown", gesture, true);
  // Swipes can finish without a click.
  $("gy-court").addEventListener("pointerup", gesture, true);
  document.addEventListener("visibilitychange", sync);
  return {
    view(which) { view = which; sync(); },
    impact(style, far, local, lane, quality) {
      const smash = style === "smash", fast = style === "drive" || smash;
      const strength = smash ? 1.10 : style === "dink" ? .58 : style === "lob" ? .81 : 1;
      if (smash) movement("wind");
      const pitch = {smash:1.16, drive:1.09, lob:1.04, dink:.89}[style] || 1;
      const tone = {perfect:1.08, great:1.04, weak:.89, save:.8}[quality] || 1;
      strike(style, (far ? .41 : .56) * strength, lane, pitch * tone);
      if (local) buzz(smash ? 32 : fast ? 24 : 12);
    },
    bounce:(far, lane) => strike("floor", far ? .26 : .34, lane),
    swish:() => movement("wind"),
    squeak:() => movement("shoe"),
    crowd:() => movement("claps"),
    countdown:(step, matchPoint) => notes([(matchPoint ? 1.5 : 1) * [660, 554, 440][step-1]], .055),
    combo(tier) {
      const chimes = [[784], [880,1109], [988,1245,1480], [1175,1480,1760,2349]];
      notes(chimes[tier - 1], .047);
    },
    point(won, final = false) {
      if (won && final) {
        notes([523,659,784,1047,1319]);
        movement("claps");
      } else if (won) notes([659,988,1319]);
      else notes([440,330], .048);
    },
    workout(hz, vibrate) { notes([hz], .055); if (vibrate) buzz(16); },
  };
}
