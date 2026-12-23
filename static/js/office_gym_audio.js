/* Original Web Audio sounds. Build each short sample once, on first use.
   Playback and music never drive the game clock or consume its random numbers. */
function officeGymAudio() {
  "use strict";
  const $ = id => document.getElementById(id);
  const key = "office.gym.audio.v1";
  const prefs = {effects:true, workout:false, music:false, vibration:false};
  const presets = {
    immersive:{effects:100, crowd:100, music:100},
    competitive:{effects:100, crowd:15, music:20},
    casual:{effects:65, crowd:45, music:55}
  };
  const volume = {...presets.immersive};
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    // Older versions shared one switch for the court and workouts.
    if (typeof saved?.effects === "boolean") prefs.workout = saved.effects;
    for (const name of Object.keys(prefs)) {
      if (typeof saved?.[name] === "boolean") prefs[name] = saved[name];
    }
    for (const name of Object.keys(volume)) {
      const level = saved?.volume?.[name];
      if (Number.isInteger(level) && level >= 0 && level <= 100) volume[name] = level;
    }
  } catch { /* Private browsing may disallow storage. */ }
  const panel = $("gy-mixer");
  const glow = $("gy-pressure");
  const quick = {effects:$("gy-audio"), workout:$("gy-music")};
  const retry = $("gy-retry");
  const Audio = window.AudioContext || window.webkitAudioContext;
  let ctx, effects, distant, crowdBus, music, background, view = "map", seed = 91;
  let confirmUntil = 0;
  const recoveryWindow = 1500;
  let previewUntil = 0, stalled = false, clockTimer, resumeStarted;
  const running = () => ctx?.state === "running" && !stalled;
  const wantsAudio = () => prefs.effects || prefs.music || prefs.workout;
  let sessionType = "auto";
  // iOS mutes Web Audio on the phone speaker while the ringer switch is on
  // silent. A "playback" session ignores the switch, like a video would; it
  // must be set within the tap. Release it when every sound is switched off.
  function session() {
    const type = wantsAudio() ? "playback" : "auto";
    if (type === sessionType || !navigator.audioSession) return;
    try {
      navigator.audioSession.type = type;
      sessionType = type;
    } catch { /* Older iOS has no audio session to change. */ }
  }
  const enabled = () => view === "workout" ? prefs.workout : prefs.effects;
  const audible = () => running() && enabled() && !document.hidden;
  const nextSound = {foot:0, shoe:0, claps:0, wind:0, reaction:0, save:0};
  const samples = new Map();
  function noise() {
    seed = (Math.imul(seed, 1664525) + 1013904223) | 0;
    return seed / 2147483648;
  }
  const rate = 24000, tau = 2 * Math.PI;

  function sample(id, duration, fill, hz = rate) {
    if (!samples.has(id)) {
      const buffer = ctx.createBuffer(1, Math.round(hz * duration), hz);
      fill(buffer.getChannelData(0));
      samples.set(id, buffer);
    }
    return samples.get(id);
  }
  function play(buffer, level, pitch = 1, delay = 0, repeat = false, pan = 0, output = effects, echo = 0) {
    const source = ctx.createBufferSource(), gain = ctx.createGain();
    source.buffer = buffer;
    source.playbackRate.value = pitch;
    source.loop = repeat;
    gain.gain.value = level;
    source.connect(gain);
    if (echo && volume.effects) {
      const send = ctx.createGain();
      send.gain.value = echo;
      gain.connect(send).connect(gymEcho());
    }
    if (pan && ctx.createStereoPanner) {
      const panner = ctx.createStereoPanner();
      panner.pan.value = pan;
      gain.connect(panner).connect(output);
    } else gain.connect(output);
    source.start(ctx.currentTime + delay);
    return source;
  }
  function normalize(data) {
    let peak = 0;
    for (const value of data) peak = Math.max(peak, Math.abs(value));
    if (peak) for (let i = 0; i < data.length; ++i) data[i] /= peak;
  }

  // One stereo room for all paddles. Send the mono hit before panning so
  // the direct sound follows the ball while reflections fill both sides.
  let impulse, room;
  function gymEcho() {
    if (room) return room;
    const hz = ctx.sampleRate;
    if (impulse?.sampleRate !== hz) {
      impulse = ctx.createBuffer(2, Math.round(2.2*hz), hz);
      const walls = [[1.8,.43,0],[23,.29,.13],[32,.32,-.95],[46,.26,.85],
        [61,.22,-.5],[79,.19,.65],[96,.15,-.84],[119,.13,.76],[153,.09,-.4]];
      for (const side of [-1, 1]) {
        const data = impulse.getChannelData(side < 0 ? 0 : 1);
        for (const [ms, gain, pan] of walls) {
          data[Math.round((ms + side*pan*.32)*hz/1000)] = gain*(1-side*pan*.24);
        }
        // Diffuse reflections build up behind the first wall return.
        // Scale the noise energy for the device rate and damp treble faster.
        const scale = .03*Math.sqrt(48000/hz);
        const smoothing = 1-Math.exp(-tau*2400/hz);
        let low = 0;
        for (let i = Math.ceil(.028*hz); i < data.length; i++) {
          const t = i/hz-.028, n = noise();
          low += smoothing*(n-low);
          data[i] += scale*(1-Math.exp(-t/.037))*
            (low*Math.exp(-t/.32) + (n-low)*Math.exp(-t/.20));
        }
      }
    }
    room = ctx.createConvolver();
    room.normalize = false;
    room.buffer = impulse;
    room.connect(effects);
    return room;
  }
  function clearEcho() {
    room?.disconnect();
    room = null;
  }

  function strike(kind, level, lane = 0, pitch = 1, delay = 0, far = false) {
    if (!audible()) return;
    const floor = kind === "floor", soft = ["dink", "lob", "drop", "tape"].includes(kind);
    const buffer = sample(kind, .32, data => {
      const hard = kind === "drive" || kind === "smash";
      // A quick plastic snap over a hollow 1 kHz pop. Keep the bounce lower.
      const modes = floor ? [[310,.027,.48],[648,.021,.45],[1070,.014,.23],[1800,.006,.18]]
        : [[310,.005,.16],[544,.006,.27],[768,.005,.42],[1015,.0072,.87],
           [1170,.0046,.62],[1460,.0037,.31],[1930,.0032,.39]];
      if (!floor && !soft) modes.push([2610,.0027,.31],[3270,.0024,.20],[4160,.0018,.22]);
      if (kind === "serve") modes.push([585,.008,.25]);
      if (hard) modes.push([2030,.006,.19],[3010,.004,.12],[223,.010,.29]);
      if (kind === "smash") modes.push([142,.015,.32],[284,.012,.27]);
      if (kind === "lob") modes.push([1220,.009,.24]);
      if (kind === "block") modes.push([460,.014,.75],[930,.011,.53]);
      if (kind === "drop") modes.push([690,.016,.63],[840,.014,.58]);
      if (kind === "rim") modes.push([2610,.016,.61],[3030,.015,.64]);
      if (kind === "tape") modes.splice(0, modes.length, [180,.038,.74], [360,.028,.72], [690,.013,.4]);
      const attack = floor || soft ? .24 : hard ? 1.2 : .95;
      for (let i = 0; i < (floor ? .18 : .09) * rate; i++) {
        const t = i / rate;
        let v = noise() * attack * Math.exp(-t/.003);
        const phase = floor ? 0 : t + .000125*(1-Math.exp(-t/.0015));
        for (const [hz, decay, gain] of modes) {
          const cycles = floor ? hz*t + .68*(1-Math.exp(-t/.008)) : hz*phase;
          v += gain * Math.sin(tau*cycles) * Math.exp(-t/decay);
        }
        data[i] = floor ? v*(1-Math.exp(-t/.00016)) : Math.tanh(.54*v)*(1-Math.exp(-t/.00009));
      }
      const reflections = floor ? [[19,.085],[36,.073],[52,.043],[87,.038],[109,.029]] : [[1.5,.34]];
      for (const [ms, gain] of reflections) {
        const shift = ms * rate / 1000;
        for (let i = data.length - 1; i >= shift; --i) data[i] += gain * data[i-shift];
      }
      normalize(data);
    });
    const echo = floor ? 0 : soft ? .72 : kind === "smash" ? 1.1 : 1;
    return play(buffer, level, pitch + noise()*.029, delay, false, (far ? .49 : .64)*lane,
      far ? distant : effects, echo);
  }
  function movement(kind, far = false, lane = 0) {
    if (!audible()) return;
    const shoe = kind === "shoe", claps = kind === "claps";
    if ((claps && !volume.crowd) || ctx.currentTime < nextSound[kind]) return;
    nextSound[kind] = ctx.currentTime + (shoe ? 1.2 : claps ? 1.5 : .25);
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
    const level = shoe ? .041 : claps ? .07 : .19;
    const sound = play(buffer, level * (far ? .65 : 1), 1 + noise()*.06, 0, false, .6*lane,
      claps ? crowdBus : far ? distant : effects);
    if (claps) trackCue(sound);
  }
  // Sweep filtered air up for a lob, down for a fast swing. A clean
  // contact gets a very short rim accent, separate from the combo notes.
  function accent(style, quality, level, lane) {
    const lob = style === "lob";
    if (lob || style === "serve" || style === "smash") {
      const air = sample(lob ? "lift" : "swing", lob ? .29 : .14, data => {
        let low = 0;
        for (let i = 0; i < data.length; ++i) {
          const t = i/data.length;
          low += (.04 + .32*(lob ? t : 1-t)) * (noise()-low);
          data[i] = low * Math.sin(Math.PI*t);
        }
      });
      play(air, level * (style === "smash" ? .37 : .21), 1 + noise()*.08, 0, false, .44*lane);
    }
    if (intensity >= 3 && style !== "dink" && style !== "lob") {
      const body = sample("body", .14, data => {
        for (let i = 0; i < data.length; ++i) {
          const t = i/rate;
          data[i] = Math.sin(tau*(152*t + .61*(1-Math.exp(-t/.013)))) * Math.exp(-t/.026);
        }
      });
      play(body, level*.045*intensity, 1 + noise()*.06, 0, false, .44*lane);
    }
    if (quality === "perfect") {
      const snap = sample("snap", .065, data => {
        for (let i = 0; i < data.length; ++i) {
          const t = i/rate;
          data[i] = (noise() + Math.sin(tau*2410*t) + .6*Math.sin(tau*3615*t)) * Math.exp(-t/.009);
        }
      });
      play(snap, level*.16, 1 + noise()*.04, .006, false, .44*lane);
    }
  }

  // One air sound follows the same position the renderer uses for the
  // shadow. No audio clock drives the ball, including in slow replays.
  let flightAir;
  function endFlight() {
    fade(flightAir);
    flightAir = null;
  }
  function track(t, x, near, style, bounced) {
    if (t >= .94) { endFlight(); return; }
    if (!volume.effects || t < .045 || paused || !audible() || view !== "court") return;
    if (!flightAir) {
      const wash = sample("flight", 3.6, data => {
        let low = 0, high = 0;
        for (let i = 0; i < data.length; ++i) {
          low += .23*(noise()-low);
          high += .05*(low-high);
          data[i] = low-high;
        }
      }, 12000);
      const gain = ctx.createGain(), pan = ctx.createStereoPanner?.();
      gain.gain.value = 0;
      if (pan) gain.connect(pan).connect(effects);
      else gain.connect(effects);
      const speed = {smash:1.45, drive:1.24, lob:.75, dink:.68}[style] || 1;
      const source = play(wash, 1, speed, 0, false, 0, gain);
      flightAir = {gain, pan, source, speed, next:0};
    }
    const now = ctx.currentTime;
    if (now < flightAir.next) return;
    flightAir.next = now + .025;
    const side = Math.max(-1, Math.min(1, (x-50)/34));
    const level = .112 * flightAir.speed * (.55 + .45*near) * Math.sin(Math.PI*t);
    flightAir.pan?.pan.setTargetAtTime(side, now, .023);
    flightAir.gain.gain.setTargetAtTime(level*(bounced ? .42 : 1), now, .024);
    flightAir.source.playbackRate.setTargetAtTime(flightAir.speed*(.84 + .27*near)*(bounced ? .78 : 1), now, .035);
  }

  function footstep(far, lane, landing) {
    if (!audible() || ctx.currentTime < nextSound.foot) return;
    nextSound.foot = ctx.currentTime + .11;
    const sole = sample("foot", .12, data => {
      let rub = 0;
      for (let i = 0; i < data.length; ++i) {
        const t = i/rate;
        rub += .22*(noise()-rub);
        data[i] = (rub*1.5 + .62*Math.sin(tau*(132*t + .5*(1-Math.exp(-t/.008))))) *
          (1-Math.exp(-t/.002))*Math.exp(-t/.023);
      }
    });
    play(sole, (far ? .073 : .117)*(landing ? 1 : .77), (landing ? .94 : 1.11) + noise()*.04,
      0, false, .62*lane, far ? distant : effects);
    if (landing) movement("shoe", far, lane);
  }

  // Air brightness, swells per loop, local detail and its pitch in Hz.
  // Only the equipped court is built. None of these textures use music.
  const courts = {
    classic:[.12,1,"room",120], gold:[.21,2,"stands",330], trinity:[.32,3,"stands",420],
    lagoon:[.28,2,"surf"], reef:[.46,3,"surf"],
    orchid:[.19,2,"birds",1720], sunset:[.13,1,"birds",1170], sunburst:[.31,3,"birds",2110],
    midnight:[.09,2,"insects",2980], dusk:[.16,3,"insects",2300],
    blaze:[.26,3,"embers",220], volcano:[.08,2,"embers",110],
    glacier:[.24,2,"ice",1530], polar:[.13,1,"ice",1120],
    eclipse:[.08,1,"space",165], cosmos:[.14,2,"space",247],
    aurora:[.20,3,"space",392], solstice:[.18,2,"space",294]
  };
  let venue, ambience;
  function environment(id) {
    const hz = 12000, [brightness, swells, detail, pitch] = courts[id];
    return sample("court-" + id, 6, data => {
      const stands = detail === "stands" ? crowdBuffer().getChannelData(0) : null;
      let air = 0, rumble = 0, crackle = 0;
      for (let i = 0; i < data.length; ++i) {
        const t = i/hz, n = noise();
        air += brightness*(n-air);
        rumble += .038*(air-rumble);
        const wave = .5 - .5*Math.cos(tau*swells*t/6);
        let v = (air + rumble) * (.4 + .6*wave);
        if (detail === "room") v += .075*Math.sin(tau*pitch*t);
        if (detail === "surf") v = (air + 1.8*rumble + .21*n*wave)*(.17 + wave);
        if (detail === "embers") {
          crackle = n > .999 ? 1 : crackle*.974;
          v += .23*crackle*(n + Math.sin(tau*pitch*t));
        }
        if (stands) v += (.7 + .5*wave)*stands[Math.floor(i*pitch/365) % stands.length];
        if (detail === "space") {
          v += (.07 + .13*wave)*Math.sin(tau*pitch*t + 3*Math.sin(tau*t/3));
        }
        // Taper the filtered noise through the loop boundary.
        data[i] = v * Math.min(1, i/144, (data.length-1-i)/144);
      }
      // Brief calls separated by quiet air, well away from the loop seam.
      if (["birds", "insects", "ice"].includes(detail)) {
        for (const start of [.62, 3.85]) {
          const ice = detail === "ice", bird = detail === "birds";
          for (let i = 0; i < hz*.7; ++i) {
            const t = i/hz;
            const trill = bird ? 3 : 11;
            const shape = ice ? Math.exp(-t*6) : Math.sin(Math.PI*trill*t)**4;
            const bend = bird ? 29*Math.sin(tau*3*t) : 0;
            data[Math.round(start*hz)+i] += .4*Math.sin(Math.PI*t/.7)*shape*Math.sin(tau*pitch*t+bend);
          }
        }
      }
      normalize(data);
    }, hz);
  }
  function courtTheme() {
    const id = $("gy-court").dataset.court;
    return Object.hasOwn(courts, id) ? id : "classic";
  }

  // Use the court's existing heat names. All sustained layers follow Sound.
  const levels = {gold:1, orange:2, fire:3, blue:4, electric:5};
  let intensity = 0, lastLevel = 0, audience, heartbeat;
  function crowdBuffer() {
    const voiceRate = 12000;
    return sample("stands", 2.7, data => {
      // Overlap soft vowel-like calls. Wrap each voice across the loop
      // boundary so there is no gap or click when a long rally continues.
      const voices = 48;
      for (let j = 0; j < voices; ++j) {
        const start = Math.floor((j + .5 + noise()*.45)*data.length/voices);
        const length = Math.floor(voiceRate*(.37 + noise()*.16));
        const hz = 365 + noise()*155, bend = 90*noise();
        let phase = 0, breath = 0;
        for (let i = 0; i < length; ++i) {
          const t = i/length;
          phase += tau*(hz + bend*t)/voiceRate;
          breath += .42*(noise()-breath);
          data[(start+i)%data.length] += t*(1-t) *
            (.46*Math.sin(phase) + .29*Math.sin(2*phase) + breath);
        }
      }
      normalize(data);
    }, voiceRate);
  }
  function pulseBuffer() {
    return sample("pulse", .6, data => {
      for (const [offset, gain] of [[0, 1], [.145, .57]]) {
        for (let i = 0; i < rate*.2; ++i) {
          const t = i/rate, phase = tau*(93*t + .85*(1-Math.exp(-t/.019)));
          data[i + Math.round(offset*rate)] += gain * (Math.sin(phase)+.57*Math.sin(2*phase)) *
            (1-Math.exp(-t/.003))*Math.exp(-t/.033);
        }
      }
    });
  }
  function layer(current, buffer, volume, speed, syncBeat = false) {
    if (!current) {
      const gain = ctx.createGain();
      gain.gain.value = 0;
      gain.connect(crowdBus);
      current = {source:play(buffer, 1, speed, 0, true, 0, gain), gain};
    }
    current.gain.gain.setTargetAtTime(volume, ctx.currentTime, .12);
    // A single clock rate keeps both beats aligned with the court light.
    if (syncBeat) current.source.playbackRate.value = speed;
    else current.source.playbackRate.setTargetAtTime(speed, ctx.currentTime, .14);
    return current;
  }
  function fade(channel) {
    if (!channel) return;
    channel.gain.gain.setTargetAtTime(0, ctx.currentTime, .012);
    channel.source.stop(ctx.currentTime + .065);
  }
  let deciding = false, paused = false, lastSmash = false;
  function mixRally() {
    const visible = view === "court" && !paused && !document.hidden;
    const active = visible && audible();
    if (!active || !volume.effects) endFlight();
    const atmosphere = active && volume.crowd > 0;
    const n = atmosphere ? intensity : 0;
    if (atmosphere && venue) {
      ambience = layer(ambience, environment(venue), deciding ? .022 : .039, 1);
    } else { fade(ambience); ambience = null; }
    // Leave space for the first heartbeat on match point. Bring the
    // stands back as the return count builds, using the same two loops.
    const pressure = atmosphere && deciding;
    if (n) audience = layer(audience, crowdBuffer(), .022*n*(pressure ? .55 : 1), .84 + .047*n);
    else { fade(audience); audience = null; }
    const speed = intensity >= 2 ? .8 + .18*(intensity-2) : .7;
    // Keep a visual match-point cue even with sound off or unavailable.
    if (glow) {
      glow.hidden = !visible || !deciding;
      if (!glow.hidden) {
        const beat = glow.firstElementChild.getAnimations()[0];
        if (beat) {
          if (!heartbeat && pressure) beat.currentTime = 0;
          beat.updatePlaybackRate(speed);
        }
      }
    }
    if (pressure || n >= 2) {
      heartbeat = layer(heartbeat, pulseBuffer(), Math.max(.019*n, pressure ? .06 : 0), speed, true);
    } else { fade(heartbeat); heartbeat = null; }
    mixMusic();
  }
  function rally(heat, style) {
    lastSmash = style === "smash";
    const next = levels[heat] || 0;
    lastLevel = next;
    const theme = courtTheme();
    if (intensity === next && venue === theme) return;
    if (venue !== theme) {
      fade(ambience);
      ambience = null;
      venue = theme;
    }
    intensity = next;
    mixRally();
  }
  function quiet() {
    // Court cleanup precedes the score event. Keep its level for the
    // point reaction, even if the winning shot is replayed first.
    intensity = 0;
    venue = null;
    endFlight();
    deciding = false;
    cancelCues();
    mixRally();
  }
  function reaction(kind, level) {
    if (!audible() || !volume.crowd || (!level && kind !== "gasp")) return;
    const now = ctx.currentTime, gasp = kind === "gasp", cheer = kind === "cheer";
    if (gasp && now < nextSound.reaction) return;
    nextSound.reaction = now + (gasp ? 1.15 : .7);
    const length = gasp ? .38 : cheer ? .64 + level*.13 : .61;
    const gain = ctx.createGain();
    gain.connect(crowdBus);
    const buffer = crowdBuffer();
    const delay = gasp ? .06 : .035, start = ctx.currentTime + delay;
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(.07 + .03*level, start + (gasp ? .09 : .16));
    gain.gain.exponentialRampToValueAtTime(.0001, start + length);
    const voice = play(buffer, 1, (gasp ? 1.05 : cheer ? .97 : .83) + noise()*.06,
      delay, false, 0, gain);
    voice.playbackRate.linearRampToValueAtTime(gasp ? 1.55 : cheer ? 1.28 : .52, start + length*.7);
    voice.stop(start + length);
    trackCue(voice);
  }

  // Count only consecutive, confirmed points. A score jump after a reconnect
  // cannot tell us who won the missing points. A spectator's "won" is always
  // true, so the scoring side identifies the team on a run.
  let run;
  function scoreReaction(board) {
    if (!board) { run = null; return ""; }
    const {scorer, a, b} = board;
    const continues = run && run.scorer === scorer &&
      ((a === run.a + 1 && b === run.b) || (b === run.b + 1 && a === run.a));
    const count = continues ? run.count + 1 : 1;
    run = {scorer, a, b, count};
    if (count === 3) return "streak";
    if (Math.min(a,b) < 2) return "";
    return a === b ? "tie" : Math.abs(a-b) === 1 ? "close" : "";
  }

  // Shape the same stands into a rising save, two waves on a tie, or
  // three rhythmic claps. Each response occupies one cancellable voice.
  function crowdCall(kind, level, delay, won = true) {
    if (!audible() || !volume.crowd || paused) return;
    const now = ctx.currentTime, save = kind === "save", streak = kind === "streak";
    if (save && now < nextSound.save) return;
    if (save) nextSound.save = now + .8;
    nextSound.reaction = now + .7;
    const duration = save ? .64 : streak ? .96 : .88;
    const buffer = sample("crowd-" + kind, duration, data => {
      const voices = crowdBuffer().getChannelData(0);
      let phase = 0, air = 0;
      for (let i = 0; i < data.length; i++) {
        const t = i/rate, u = t/duration;
        // Read the 12 kHz voices at a changing speed for a pitch sweep.
        phase += save ? .44 + .43*u : .48 + .19*Math.sin(Math.PI*u);
        const swell = save ? Math.sin(Math.PI*u) : streak ? .52 :
          .32 + .68*Math.sin(2*Math.PI*u)**2;
        const envelope = Math.min(1, t/.065, (duration-t)/.19);
        let voice = swell*voices[Math.floor(phase)];
        // Let the stands fade in before the first clap so all three cut through.
        if (streak && t >= .08) {
          const hiss = noise();
          air += .23*(hiss-air);
          voice += .8*Math.exp(-((t-.08) % .32)/.062)*(hiss-air);
        }
        data[i] = envelope*voice;
      }
    });
    cue(buffer, (save ? .12 : .17) + .012*level, won ? 1 : .92, delay, 0, crowdBus);
  }

  function pluck(data, offset, hz, gain) {
    for (let i = 0; i < .55*rate && i + offset < data.length; ++i) {
      const t = i / rate, phase = tau*hz*t;
      data[i+offset] += gain * (1-Math.exp(-t/.002)) * Math.exp(-t/.112) *
        (Math.sin(phase) + .31*Math.sin(2*phase)*Math.exp(-t/.05));
    }
  }
  // Schedule the short sequences on the audio clock. Dropping the court
  // or muting it cancels even a source waiting for the post-smash gap.
  const cues = new Set();
  let charge;
  function cue(buffer, level, pitch = 1, delay = 0, lane = 0, output = effects) {
    return trackCue(play(buffer, level, pitch, delay, false, .44*lane, output));
  }
  function trackCue(source) {
    cues.add(source);
    source.onended = () => cues.delete(source);
    return source;
  }
  function cancelCues() {
    for (const source of cues) source.stop();
    cues.clear();
    charge = null;
  }
  function phrase(id, pitches, spacing) {
    return sample(id, .55 + spacing*(pitches.length-1), data => {
      pitches.forEach((hz, i) => pluck(data, Math.round(i*spacing*rate), hz, 1));
    });
  }
  function opening() {
    if (!audible()) return;
    cue(phrase("entrance", [196,294,392,587], .113), .092);
  }
  function countdown(step, urgent) {
    if (!audible()) return;
    const speed = [0,1.35,1.12,.96][step];
    cue(pulseBuffer(), (urgent ? .14 : .105) * (1.15 - step*.1), speed);
    notes([(urgent ? 1.5 : 1) * [660,554,440][step-1]], .045);
  }

  // The arming cue belongs to the local control. The release belongs
  // to the actual contact, including an opponent or a replay.
  const motifs = {
    comet:[1175,784,392,196], frost:[1568,2349,1976,2637],
    orbit:[392,659,1047,784], sync:[392,784,392,784]
  };
  function arm(id) {
    if (charge) charge.stop();
    charge = null;
    if (id && audible()) {
      charge = cue(phrase("charge", [262,392,523,784], .052), .05,
        {comet:1, frost:1.5, orbit:.8}[id]);
    }
  }
  function release(id, lane) {
    if (!audible() || !motifs[id]) return;
    cue(phrase("shot-" + id, motifs[id], id === "orbit" ? .081 : .039), .068, 1, .015, lane);
  }
  const smashGap = .18;
  function result(won, {title, deficit, smash}) {
    quiet();
    const level = lastLevel;
    lastLevel = 0;
    lastSmash = false;
    if (!audible()) return;
    if (!won && !title) {
      reaction("groan", level);
      feedback(false);
      return;
    }
    const gap = smash ? smashGap : 0;
    const comeback = deficit >= 2;
    if (comeback) cue(phrase("rally-back", [294,370,440,587], .068), .074, 1, gap);
    const start = gap + (comeback ? .29 : 0);
    const fanfare = title ? [392,523,659,784,1047,784,1047,1319,1568] : [523,659,784,1047,1319];
    cue(phrase(title ? "champion" : "winner", fanfare, title ? .138 : .094), .09, 1, start);
    if (title) cue(phrase("brass", [196,262,330,392,523], .276), .074, 1, start);
    ovation(title, smash, level, gap);
  }
  function ovation(title, smash, level, gap) {
    if (!volume.crowd) return;
    // Shape a separate crowd swell, so even a short winning rally can
    // draw a full response without extending play or delaying the UI.
    const duration = title ? 2.35 : smash ? 1.45 : 1.05;
    const crowd = sample("ovation-" + duration, duration, data => {
      const voices = crowdBuffer().getChannelData(0);
      let clap = 0;
      for (let i = 0; i < data.length; ++i) {
        const t = i/rate;
        clap = noise() > .993 ? 1 : clap*.991;
        const envelope = Math.min(1, t/.095, (duration-t)/(duration*.55));
        data[i] = envelope * (voices[i >> 1] + .43*clap*noise());
      }
    });
    cue(crowd, (title || smash ? .22 : .13) + level*.012, 1, gap, 0, crowdBus);
  }

  function notes(frequencies, level = .078) {
    if (!audible()) return;
    const bell = sample("bell", .55, data => pluck(data, 0, 660, 1));
    frequencies.forEach((hz, i) => play(bell, level, hz/660, i*.094));
  }
  function feedback(won) {
    if (won) notes([659,988,1319]);
    else notes([440,330], .048);
  }
  function buzz(ms) {
    if (prefs.vibration && !document.hidden) navigator.vibrate?.(ms);
  }
  // The two volume controls stay independent. Only their shared output
  // dips around contact, so restoring it cannot change the player's mix.
  function clearForHit(smash) {
    if (!audible() || !volume.effects) return;
    const gain = background.gain, now = ctx.currentTime;
    gain.cancelScheduledValues(now);
    gain.setTargetAtTime(smash ? .23 : .38, now, .003);
    gain.setTargetAtTime(1, now + (smash ? .115 : .075), .066);
  }
  function balance() {
    const court = prefs.effects && !document.hidden && view !== "workout";
    const workout = prefs.workout && !document.hidden && view === "workout";
    const now = ctx.currentTime;
    effects.gain.setTargetAtTime(workout ? 1 : court ? volume.effects/100 : 0, now, .008);
    crowdBus.gain.setTargetAtTime(court ? volume.crowd/100 : 0, now, .008);
    music.gain.setTargetAtTime((view === "court" ? .018 : .044)*volume.music/100, now, .045);
  }
  function mix() {
    if (!ctx) return;
    if (!audible()) cancelCues();
    if (!audible() || !volume.effects) clearEcho();
    mixRally();
    balance();
  }
  let melody, rhythm, answer;
  // Four bars at 120 BPM. The two-second drum pattern and the eight-second
  // answer share the theme's clock, even when the map tune is already playing.
  function themeBuffer() {
    return sample("theme", 8, data => {
      const tune = [659,0,784,880,0,784,0,587, 523,0,659,0,0,587,0,0,
                    494,0,587,784,0,659,0,587, 440,0,523,0,587,0,0,0];
      tune.forEach((hz,i) => {
        if (hz) pluck(data, i*rate/4, hz, .65);
        if (i%4 === 0) pluck(data, i*rate/4, [165,131,196,147][i>>3], 1);
      });
    });
  }
  function rhythmBuffer() {
    return sample("rhythm", 2, data => {
      // A rounded kick, a hollow backbeat and a quiet offbeat shaker.
      for (let step = 0; step < 8; step++) {
        const offbeat = step % 2, kick = step % 4 === 0;
        const decay = kick ? .052 : offbeat ? .014 : .031;
        const offset = step*rate/4;
        let last = 0;
        for (let i = 0; i < rate*.24; i++) {
          const t = i/rate;
          let tone;
          if (offbeat) {
            const hiss = noise();
            tone = .32*(hiss-last);
            last = hiss;
          } else if (kick) {
            const phase = tau*(76*t + 1.8*(1-Math.exp(-t/.016)));
            tone = Math.sin(phase) + .42*Math.sin(2*phase) + .2*Math.sin(3*phase);
          } else tone = .52*Math.sin(tau*214*t) + .29*Math.sin(tau*339*t);
          data[offset+i] = tone*(1-Math.exp(-t/.002))*Math.exp(-t/decay);
        }
      }
    });
  }
  function answerBuffer() {
    return sample("answer", 8, data => {
      // Syncopated fifths and octaves over the same Em, C, G, D bass line.
      [165,131,196,147].forEach((root, bar) => {
        const start = bar*rate*2;
        for (const [step, multiple] of [[1,1.5],[3,2],[4,3],[7,2],[9,1.5],[11,3],[13,2]]) {
          pluck(data, start + step*rate/8, root*multiple, step === 4 ? .48 : .72);
        }
      });
    });
  }
  function musicPart(buffer) {
    const source = ctx.createBufferSource(), gain = ctx.createGain();
    source.buffer = buffer;
    source.loop = true;
    gain.gain.value = 0;
    source.connect(gain).connect(music);
    const now = ctx.currentTime, start = melody?.start ?? now;
    source.start(now, (now-start) % buffer.duration);
    return {source, level:gain.gain, start};
  }
  function mixMusic() {
    const playing = running() && prefs.music && volume.music && !document.hidden && view !== "workout";
    const court = playing && view === "court";
    if (!court && rhythm) {
      rhythm.source.stop();
      answer.source.stop();
      rhythm = answer = null;
    }
    if (!playing) {
      melody?.source.stop();
      melody = null;
      return;
    }
    melody ??= musicPart(themeBuffer());
    // Change gains in place. A point or pause releases the tension without
    // restarting the phrase. Muting court effects leaves Music independent.
    const now = ctx.currentTime;
    const level = court && !paused ? Math.max(intensity, deciding ? 2 : 0) : 0;
    melody.level.setTargetAtTime(paused ? 0 : 1 - .05*level, now, .09);
    if (!court) return;
    rhythm ??= musicPart(rhythmBuffer());
    answer ??= musicPart(answerBuffer());
    const rise = level ? .16 : .045;
    rhythm.level.setTargetAtTime(level ? 1 + .3*level : 0, now, rise);
    answer.level.setTargetAtTime(level >= 2 ? .36*level : 0, now, rise);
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
    renderMixer();
    retry.hidden = !Audio || running() || !wantsAudio();
  }
  // Some mobile browsers still report "running" when the audio clock
  // has stopped after an interruption. Only check while visible.
  function watchClock() {
    if (clockTimer) return;
    const start = ctx.currentTime;
    clockTimer = setTimeout(() => {
      clockTimer = null;
      if (!running() || document.hidden || !wantsAudio()) return;
      if (ctx.currentTime > start) return watchClock();
      stalled = true;
      sync();
    }, 1200);
  }
  function sync() {
    if (document.hidden || !wantsAudio() || !running()) {
      clearTimeout(clockTimer);
      clockTimer = null;
    } else {
      resumeStarted = null;
      watchClock();
    }
    if (document.hidden || !prefs.effects || view !== "map") previewUntil = 0;
    render();
    if (ctx && ctx.state !== "closed") mix();
    if (running() && previewUntil) {
      const timely = performance.now() < previewUntil;
      previewUntil = 0;
      if (timely && panel.open && !test.disabled) playPreview();
    }
    if (running() && confirmUntil) {
      const timely = performance.now() < confirmUntil;
      confirmUntil = 0;
      if (timely && view === "workout") notes([660]);
      else if (timely) strike("normal", .45);
    }
  }
  // A browser can leave resume() pending indefinitely. Trust the actual state
  // and skip missed shots rather than playing a backlog after an interruption.
  function unlock(gesture = true) {
    if (!Audio || document.hidden) return;
    session();
    if (running() || !wantsAudio()) return;
    try {
      // A stuck context cannot be repaired by scheduling more sources.
      // Replace it on a gesture, never in a background timer.
      if (stalled || (resumeStarted != null && performance.now() - resumeStarted > recoveryWindow)) {
        if (!gesture) return;
        ctx.onstatechange = null;
        ctx.close().catch(() => {});
        ctx = null;
        stalled = false;
        resumeStarted = null;
      }
      if (!ctx || ctx.state === "closed") {
        const audio = new Audio({latencyHint:"interactive"});
        effects = audio.createGain();
        distant = audio.createBiquadFilter();
        distant.type = "lowpass";
        distant.frequency.value = 2850;
        distant.Q.value = -.5;
        distant.connect(effects);
        crowdBus = audio.createGain();
        music = audio.createGain();
        background = audio.createGain();
        effects.gain.value = crowdBus.gain.value = music.gain.value = 0;
        effects.connect(audio.destination);
        crowdBus.connect(background);
        music.connect(background);
        background.connect(audio.destination);
        clearEcho();
        cues.clear();
        melody = rhythm = answer = null;
        audience = heartbeat = charge = flightAir = ambience = null;
        for (const kind of Object.keys(nextSound)) nextSound[kind] = 0;
        resumeStarted = null;
        ctx = audio;
        ctx.onstatechange = sync;
      }
      if (!running()) {
        resumeStarted ??= performance.now();
        const audio = ctx;
        audio.resume().then(() => { if (ctx === audio) sync(); }, render);
      }
    } catch { /* The retry control stays available if initialization fails. */ }
    sync();
  }
  // The preset is derived from the levels, so a custom mix needs no
  // extra saved flag and restoring a preset keeps all four opt-ins.
  const sliders = [...panel.querySelectorAll("[data-volume]")];
  const choices = [...panel.querySelectorAll("[data-preset]")];
  const test = $("gy-mix-test");
  const descriptions = {
    immersive:"Full crowd, court ambience and impact.",
    competitive:"Clear paddle hits with a quieter crowd.",
    casual:"Softer impacts and background sound.",
    custom:"Custom mix · Choose a preset to reset."
  };
  function renderMixer() {
    if (!test) return;
    const preset = Object.keys(presets).find(id =>
      Object.keys(volume).every(name => presets[id][name] === volume[name]));
    for (const btn of choices) {
      btn.disabled = !Audio;
      btn.setAttribute("aria-pressed", String(btn.dataset.preset === preset));
    }
    $("gy-mix-summary").textContent = descriptions[preset || "custom"];
    for (const input of sliders) {
      const value = volume[input.dataset.volume];
      input.disabled = !Audio;
      input.value = value;
      input.nextElementSibling.value = value + "%";
      input.setAttribute("aria-valuetext", value + " percent");
    }
    test.disabled = !Audio || !prefs.effects || (!volume.effects && !volume.crowd);
  }
  function save() {
    try { localStorage.setItem(key, JSON.stringify({...prefs, volume})); } catch { /* Tab only. */ }
  }
  function adjust(levels) {
    Object.assign(volume, levels);
    renderMixer();
    if (ctx && ctx.state !== "closed") mix();
  }
  for (const input of sliders) {
    input.oninput = () => adjust({[input.dataset.volume]:input.valueAsNumber});
    input.onchange = save;
  }
  for (const btn of choices) btn.onclick = () => {
    adjust(presets[btn.dataset.preset]);
    save();
  };
  function playPreview() {
    cancelCues();
    clearEcho();
    clearForHit(true);
    trackCue(strike("smash", .68, -.65, 1.16));
    trackCue(strike("floor", .29, .6, 1, .34, true));
    ovation(false, false, 3, .43);
  }
  function requestPreview() {
    confirmUntil = 0;
    previewUntil = performance.now() + recoveryWindow;
    if (running()) sync();
    else unlock();
  }
  if (test) {
    test.onclick = requestPreview;
    panel.addEventListener("close", () => {
      previewUntil = 0;
      if (view === "map") { cancelCues(); clearEcho(); }
    });
  }
  function set(name, value) {
    prefs[name] = value;
    $("gy-" + name + "-switch").checked = value;
    save();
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
  retry.onclick = () => {
    if (test && !test.disabled) requestPreview();
    else unlock();
  };
  $("gy-mix-open").onclick = () => panel.showModal();
  render();
  function gesture(event) {
    // A successful automatic resume must not turn a retry tap into a mute.
    const activating = event.type === "click" || event.key === " " || event.key === "Enter";
    if (activating && (event.target === retry || test?.contains(event.target) ||
        Object.values(quick).includes(event.target))) return;
    unlock();
  }
  document.addEventListener("click", gesture, true);
  document.addEventListener("keydown", gesture, true);
  // Swipes can finish without a click.
  $("gy-court").addEventListener("pointerup", gesture, true);
  function restore() {
    if (ctx && !document.hidden) unlock(false);
    sync();
  }
  document.addEventListener("visibilitychange", restore);
  window.addEventListener("pageshow", restore);
  return {
    view(which) {
      view = which;
      run = null;
      cancelCues();
      clearEcho();
      venue = null;
      endFlight();
      paused = deciding = lastSmash = false;
      intensity = lastLevel = 0;
      // Prepare ambience while waiting for the first serve.
      if (view === "court" && ctx && prefs.effects && volume.crowd) {
        const prepare = () => {
          if (view !== "court" || !audible()) return;
          crowdBuffer();
          environment(courtTheme());
        };
        if (window.requestIdleCallback) window.requestIdleCallback(prepare);
        else setTimeout(prepare, 0);
      }
      sync();
    },
    track, endFlight, footstep, rally, quiet, feedback, opening, countdown, arm, release, result,
    pressure(value) {
      if (deciding === value) return;
      deciding = value;
      mixRally();
    },
    pause(value) {
      paused = value;
      if (paused) { cancelCues(); clearEcho(); }
      mixRally();
    },
    sideOut() { notes([587,440], .035); },
    tape(lane) {
      strike("tape", .43, lane);
      reaction("gasp", intensity);
    },
    impact(style, far, local, lane, quality, special, contact) {
      const smash = style === "smash", fast = style === "drive" || smash;
      const strength = smash ? 1.10 : style === "dink" ? .58 : style === "lob" ? .81 : 1;
      const level = (far ? .46 : .62) * strength;
      if (local && charge) arm(null);
      if (quality === "save") movement("shoe", far, lane);
      const pitch = {smash:1.16, drive:1.09, lob:1.04, dink:.89}[style] || 1;
      const tone = {perfect:1.08, great:1.04, weak:.89, save:.8}[quality] || 1;
      clearForHit(smash);
      strike(quality === "weak" ? "rim" : contact || style, level, lane, pitch * tone, 0, far);
      if (audible()) {
        accent(style, quality, level, lane);
        if (special) release(special, lane);
        if (quality === "save") crowdCall("save", intensity, .065);
        else if (smash || ((deciding || intensity >= 2) && quality === "perfect")) {
          reaction("gasp", intensity);
        }
      }
      if (local) {
        const perfect = quality === "perfect";
        buzz(smash && perfect ? [40,24,12] : (smash ? 40 : fast ? 24 : 12) + (perfect ? 8 : 0));
      }
    },
    bounce(far, lane, style) {
      const weight = {dink:.65, lob:1.12, smash:1.22, drive:1.08}[style] || 1;
      strike("floor", (far ? .24 : .32)*weight, lane, .8 + .2*weight, 0, far);
    },
    miss(far, lane) {
      movement("wind", far, lane);
      if (!lastSmash) strike("floor", far ? .12 : .18, lane, .83, .16, far);
    },
    swish:() => movement("wind"),
    crowd:() => movement("claps"),
    combo(tier) {
      const chimes = [[784], [880,1109], [988,1245,1480], [1175,1480,1760,2349]];
      notes(chimes[tier - 1], .047);
    },
    point(won, final = false, board = null) {
      quiet();
      const response = scoreReaction(board);
      const level = response === "close" ? Math.max(2, lastLevel) : lastLevel;
      const smash = won && lastSmash && !final;
      lastSmash = false;
      lastLevel = 0;
      // Save the pause after a winning smash and keep one crowd response
      // even when a streak, tie and smash coincide.
      if (response === "streak" || response === "tie") {
        crowdCall(response, level, smash ? smashGap : .035, won);
      } else if (smash) {
        if (audible()) ovation(false, true, level, smashGap);
      } else {
        reaction(won ? "cheer" : "groan", level);
        if (won && level >= 2 && !final) movement("claps");
      }
      if (smash) {
        if (audible()) cue(phrase("smash-point", [659,988,1319], .094), .078, 1, smashGap);
      } else if (won && final) {
        notes([523,659,784,1047,1319]);
        movement("claps");
      } else feedback(won);
    },
    workout(hz, vibrate) { notes([hz], .055); if (vibrate) buzz(16); },
  };
}
