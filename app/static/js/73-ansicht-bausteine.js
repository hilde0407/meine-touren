/* =====================  3.107.0 Bausteine für 3D-Ansichten (Gleitschirmflug; später auch Ski Alpin und andere Sportarten)  =====================
   Zwei eigenständige Bausteine ohne Texte einer Sportart und ohne Bezug auf die Flug-Rechnung. Die Wörter (Beschriftungen, Hinweise) liefert die aufrufende Seite.

   AnsichtVollbild({box, stage, ctl, cls, htmlCls, onChange, onResize, tapNurZeigen})
     Vollbild für eine Ansicht. Mit Fullscreen-API (requestFullscreen, mit webkit-Präfix); fehlt sie (iPhone-Safari) oder wird sie abgelehnt, gilt als Ersatz eine fixierte Ebene über
     der ganzen Seite (CSS-Klasse cls, position:fixed, 100dvh) mit derselben Bedienung. Im Vollbild liegt die Bedienung (ctl: Liste von Elementen) über dem Bild; ein Tipp aufs Bild blendet sie ein
     und aus (Klasse „off“), nach 4 s blendet sie sich von selbst aus (poke). Beenden: Knopf, Escape, Zurück (der Baustein legt dafür einen Verlaufseintrag an, Zurück verlässt zuerst das Vollbild).
     Methoden: isOn(), enter(), leave(), toggle(), poke(), destroy(). box.dataset.vollbild = "" | "api" | "ersatz" (für Tests). onChange(an) nach jedem Wechsel; onResize() nach Wechsel, Drehen und Größenänderung.
   Kamera3D
     Kamera-Modi als reine Rechnung (ohne WebGL, ohne DOM): MODI = Reihenfolge der Modi; orbit(st, c), chase(st, c), cine(st, c) liefern {eye, target, fov, near, far, sky, fog, needDet}.
     st ist der Zustand der Kamera (neu: Kamera3D.neu()), c der Kontext der Ansicht (Position des Piloten bzw. Sportlers cur, Gelände ground(x,y), Sicht los(...), Zeitfunktionen at(t) und heading(t,w) …).
     Umkreisen (orbit) und Kino (cine) stammen unverändert aus der Begleit-App „Flugbuch“ (js/terrain3d.js); Verfolger (chase) ist die Kamera der Meine-Touren-Version bis 3.106. */
(function (root) {
  "use strict";

  /* ---------------------------------------------------------------- Vollbild */
  function AnsichtVollbild(o) {
    const box = o.box,
      stage = o.stage || box,
      ctl = (o.ctl || []).filter(Boolean),
      cls = o.cls || "vollbild",
      de = document.documentElement,
      id = "av" + Math.random().toString(36).slice(2, 8);
    let on = false,
      apiAktiv = false,
      pushed = false,
      popping = false,
      hideT = 0,
      dead = false,
      tapS = null;
    const fsEl = () => document.fullscreenElement || document.webkitFullscreenElement || null,
      kannApi = () => !!(box.requestFullscreen || box.webkitRequestFullscreen),
      dauer = () => o.dauer || root.AV_DAUER || 4000, // root.AV_DAUER: reiner Test-Haken (ms), in der Produktion nie gesetzt
      groesse = () => {
        if (o.onResize) {
          requestAnimationFrame(() => o.onResize());
          setTimeout(() => o.onResize(), 250);
          setTimeout(() => o.onResize(), 700); // der Wechsel in die echte Vollbildgröße dauert auf dem Handy etwas
        }
      };
    const zeigen = () => ctl.forEach(e => e.classList.remove("off")),
      verstecken = () => {
        ctl.forEach(e => e.classList.add("off"));
        if (o.onHide) o.onHide();
      };
    /* Bedienung zeigen und die Ausblendzeit neu starten (nur im Vollbild; sonst bleibt sie sichtbar) */
    function poke() {
      zeigen();
      clearTimeout(hideT);
      if (on) hideT = setTimeout(verstecken, dauer());
    }
    function aendern() {
      box.classList.toggle(cls, on);
      if (o.htmlCls) de.classList.toggle(o.htmlCls, on);
      box.dataset.vollbild = on ? (apiAktiv ? "api" : "ersatz") : "";
      zeigen();
      clearTimeout(hideT);
      if (on) hideT = setTimeout(verstecken, dauer());
      if (o.onChange) o.onChange(on);
      groesse();
    }
    function enter() {
      if (on || dead) return;
      on = true;
      apiAktiv = false;
      try {
        history.pushState({[id]: 1}, "");
        pushed = true;
      } catch (e) {
        pushed = false;
      }
      aendern();
      const rq = box.requestFullscreen || box.webkitRequestFullscreen;
      if (rq) {
        try {
          const p = rq.call(box);
          if (p && p.then)
            p.then(
              () => {
                if (on) {
                  apiAktiv = !!fsEl();
                  box.dataset.vollbild = apiAktiv ? "api" : "ersatz";
                }
              },
              () => {
                /* abgelehnt (z. B. in einem Rahmen): die fixierte Ebene gilt weiter */
              }
            );
        } catch (e) {
          /* Ersatzebene bleibt */
        }
      }
    }
    function leave(ausVerlauf) {
      if (!on) return;
      on = false;
      clearTimeout(hideT);
      const warApi = apiAktiv;
      apiAktiv = false;
      if (fsEl()) {
        try {
          (document.exitFullscreen || document.webkitExitFullscreen).call(document);
        } catch (e) {
          /* egal */
        }
      }
      if (pushed && !ausVerlauf) {
        pushed = false;
        popping = true;
        history.back();
      }
      pushed = false;
      aendern();
      return warApi;
    }
    const toggle = () => (on ? leave() : enter());
    /* Browser beendet das Vollbild selbst (Escape, Zurück-Geste des Handys) */
    const onFs = () => {
      if (dead) return;
      const e = fsEl();
      if (on && e === box) {
        apiAktiv = true;
        box.dataset.vollbild = "api";
      } else if (on && apiAktiv && !e) leave();
      groesse();
    };
    const onPop = () => {
      if (popping) {
        popping = false;
        return;
      }
      pushed = false;
      if (on) leave(true);
    };
    const onKey = e => {
      if (e.key === "Escape" && on) {
        e.preventDefault();
        leave();
      }
    };
    document.addEventListener("fullscreenchange", onFs);
    document.addEventListener("webkitfullscreenchange", onFs);
    addEventListener("popstate", onPop);
    document.addEventListener("keydown", onKey);
    const onRot = () => on && groesse();
    addEventListener("orientationchange", onRot);
    addEventListener("resize", onRot);
    /* Bedienung antippen oder bedienen: Ausblendzeit neu starten */
    for (const e of ctl) {
      for (const t of ["pointerdown", "input", "keydown", "focusin"]) e.addEventListener(t, () => on && poke());
    }
    /* Tipp aufs Bild (kein Ziehen, kurz): Bedienung ein/aus; in Ansichten, in denen der Tipp etwas anderes tut (Kino), nur einblenden */
    stage.addEventListener(
      "pointerdown",
      e => {
        tapS = on && !ctl.some(c => c.contains(e.target)) && e.isPrimary !== false ? {x: e.clientX, y: e.clientY, t: Date.now()} : null;
      },
      true
    );
    stage.addEventListener(
      "pointerup",
      e => {
        const s = tapS;
        tapS = null;
        if (!s || !on || Date.now() - s.t > 350 || Math.abs(e.clientX - s.x) > 10 || Math.abs(e.clientY - s.y) > 10) return;
        if (o.tapNurZeigen && o.tapNurZeigen()) return poke();
        if (ctl[0] && ctl[0].classList.contains("off")) poke();
        else {
          clearTimeout(hideT);
          verstecken();
        }
      },
      true
    );
    return {
      isOn: () => on,
      enter,
      leave: () => leave(),
      toggle,
      poke,
      kannApi,
      destroy() {
        // Seite wird verlassen: kein history.back() (die Seite wechselt gerade selbst), Vollbild der Browser-API beenden
        dead = true;
        on = false;
        pushed = false;
        clearTimeout(hideT);
        document.removeEventListener("fullscreenchange", onFs);
        document.removeEventListener("webkitfullscreenchange", onFs);
        removeEventListener("popstate", onPop);
        document.removeEventListener("keydown", onKey);
        removeEventListener("orientationchange", onRot);
        removeEventListener("resize", onRot);
        if (fsEl()) {
          try {
            (document.exitFullscreen || document.webkitExitFullscreen).call(document);
          } catch (e) {
            /* egal */
          }
        }
        box.classList.remove(cls);
        if (o.htmlCls) de.classList.remove(o.htmlCls);
        box.dataset.vollbild = "";
      },
    };
  }

  /* ---------------------------------------------------------------- Kamera-Modi */
  const SHOT = 9000, // Dauer einer Einstellung im Kino (ms)
    SHOTS = ["chase", "side", "orbit", "front", "high"]; // Verfolger, Vorbeiflug, Umkreisen, Gegenblick, Überblick
  const Kamera3D = {
    MODI: ["orbit", "chase", "pilot", "cine"],
    SHOT,
    SHOTS,
    neu: () => ({orbP: null, camE: null, camT: null, camLift: 0, camClock: 0, camLast: 0, camK: -1, camAnchor: null, hdg: 0, shot: ""}),
    /** Zustand zurücksetzen (Moduswechsel, großer Zeitsprung) */
    zuruecksetzen(st) {
      st.orbP = st.camE = st.camT = st.camAnchor = null;
      st.camLift = 0;
      st.camLast = 0;
      st.camK = -1;
      st.camClock = 0;
      st.shot = "";
    },
    /** Tipp im Kino: sofort die nächste Einstellung */
    naechsteEinstellung(st) {
      st.camClock = (Math.floor(st.camClock / SHOT) + 1) * SHOT;
    },

    /* Umkreisen (Flugbuch): bei Zoom 1 passt der ganze Flug ins Bild; je weiter herangezoomt, desto mehr folgt die Kamera dem Piloten.
       c: cur (Position [x, y, z echt]), zoom, W, H, zex, minZ, cx, cy, midZ, sphR (Radius der Kugel um den Flug), yaw, pitch, span, playing, dtf (ms seit dem letzten Bild),
          ground(x, y), los(ex, ey, ez, tx, ty, tz, margin) */
    orbit(st, c) {
      const fol = Math.max(0, Math.min(1, (c.zoom - 1.15) / 0.9)),
        c0 = [c.cx, c.cy, (c.midZ - c.minZ) * c.zex],
        cz = (c.cur[2] - c.minZ) * c.zex,
        target = [c0[0] + (c.cur[0] - c0[0]) * fol, c0[1] + (c.cur[1] - c0[1]) * fol, c0[2] + (cz - c0[2]) * fol],
        hf = 2 * Math.atan((Math.tan(0.4) * c.W) / c.H),
        r = ((c.sphR / Math.sin(Math.min(0.8, hf) / 2)) * 1.05) / c.zoom,
        eyeAt = pe => [target[0] + r * Math.sin(c.yaw) * Math.cos(pe), target[1] - r * Math.cos(c.yaw) * Math.cos(pe), target[2] + r * Math.sin(pe)];
      // Freie Sicht: liegt ein Berg zwischen Kamera und Ziel, steigt die Kamera, bis der Blick frei ist
      let pe = c.pitch;
      for (let it = 0; it < 24 && pe < 1.5; it++) {
        const e = eyeAt(pe);
        if (c.los(e[0], e[1], e[2] / c.zex + c.minZ, target[0], target[1], target[2] / c.zex + c.minZ, (r * 0.012) / c.zex)) break;
        pe = Math.min(1.5, pe + 0.05);
      }
      st.orbP = c.playing && st.orbP !== null && c.dtf ? st.orbP + (pe - st.orbP) * (1 - Math.exp(-c.dtf / 300)) : pe;
      return {eye: eyeAt(st.orbP), target, fov: 0.8, near: r * 0.02, far: r * 14 + 40000, sky: [0.1, 0.2, 0.33], fog: 0.11 / (r + c.span * 2 + 6000), needDet: c.zoom > 2.5, r};
    },

    /* Verfolger (Meine Touren, unverändert seit 3.105.5): hinter und über dem Piloten, weich nachgeführt. c: cur, zoom, dtc (ms), ground(x,y), heading(t, w), tn */
    chase(st, c) {
      const h = c.heading(c.tn, 5000),
        sk = c.sk || 1; // Maßstab der Abstände (Sportarten mit Läufer statt Gleitschirm: kleiner)
      if (h !== null) st.hdg = h;
      const fx = Math.sin(st.hdg),
        fy = Math.cos(st.hdg),
        D = 1 / c.zoom,
        e = [c.cur[0] - fx * 110 * sk * D, c.cur[1] - fy * 110 * sk * D, c.cur[2] + 35 * sk * D],
        tg = [c.cur[0] + fx * 15 * sk, c.cur[1] + fy * 15 * sk, c.cur[2]];
      e[2] = Math.max(e[2], c.ground(e[0], e[1]) + Math.max(4, 12 * sk));
      if (!st.camE) {
        st.camE = e.slice();
        st.camT = tg.slice();
      } else {
        const a1 = 1 - Math.exp(-c.dtc / 500),
          a2 = 1 - Math.exp(-c.dtc / 300);
        for (let i = 0; i < 3; i++) {
          st.camE[i] += (e[i] - st.camE[i]) * a1;
          st.camT[i] += (tg[i] - st.camT[i]) * a2;
        }
      }
      return {
        eye: [st.camE[0], st.camE[1], Math.max(st.camE[2], c.ground(st.camE[0], st.camE[1]) + Math.max(3, 8 * sk))],
        target: st.camT.slice(),
        fov: 0.95,
        near: Math.max(0.5, 5 * sk),
        far: 120000,
        sky: [0.6, 0.77, 0.93],
        fog: 0.00003,
        needDet: true,
      };
    },

    /* Kino (Flugbuch): wechselnde Einstellungen (Verfolger, Vorbeiflug, Umkreisen, Gegenblick, Überblick), weich nachgeführt, mit Sichtprüfung (camLift).
       c: wie bei chase, dazu playing, speed (Flugsekunden je Sekunde), dtc (ms), at(t) → Position, los(...). Ergebnis: eye/target in echten Metern (nicht überhöht), lift = Anhebung der Kamera. */
    cine(st, c) {
      st.camClock += c.dtc;
      const sk = c.sk || 1,
        sp = Math.max(1, c.playing ? c.speed : 1),
        k = Math.floor(st.camClock / SHOT),
        kind = SHOTS[k % SHOTS.length],
        h = c.heading(c.tn, 5000);
      if (h !== null) st.hdg = h;
      const fx = Math.sin(st.hdg),
        fy = Math.cos(st.hdg),
        rx = fy,
        ry = -fx,
        D = (1 + Math.min(sp, 300) / 90) / c.zoom,
        P = c.cur,
        gCur = c.ground(P[0], P[1]);
      if (k !== st.camK) {
        st.camK = k;
        const A = c.at(c.tn + (7000 * Math.min(sp, 30)) / 10 + 3000),
          sd = k % 2 ? 1 : -1;
        st.camAnchor = kind === "side" ? [A[0] + rx * 150 * sk * D * sd, A[1] + ry * 150 * sk * D * sd, A[2] + 12 * sk * D] : [A[0], A[1], A[2] + 25 * sk * D];
      }
      st.shot = kind;
      let e;
      if (kind === "chase") e = [P[0] - fx * 110 * sk * D, P[1] - fy * 110 * sk * D, P[2] + 35 * sk * D];
      else if (kind === "orbit") {
        const ang = st.camClock * 0.00032 + k;
        e = [P[0] + Math.sin(ang) * 170 * sk * D, P[1] + Math.cos(ang) * 170 * sk * D, P[2] + 55 * sk * D];
      } else if (kind === "high") e = [P[0] - fx * 200 * sk * D, P[1] - fy * 200 * sk * D, P[2] + 260 * sk * D];
      else e = st.camAnchor.slice();
      const tg = [P[0] + fx * 15 * sk, P[1] + fy * 15 * sk, P[2]];
      e[2] = Math.max(e[2], c.ground(e[0], e[1]) + Math.max(4, 12 * sk));
      let sprung = false;
      if (!st.camE) {
        st.camE = e.slice();
        st.camT = tg.slice();
        st.camLift = 0;
        sprung = true;
      } else {
        const a1 = 1 - Math.exp(-c.dtc / (800 / Math.max(1, sp / 6))),
          a2 = 1 - Math.exp(-c.dtc / (450 / Math.max(1, sp / 6)));
        for (let i = 0; i < 3; i++) {
          st.camE[i] += (e[i] - st.camE[i]) * a1;
          st.camT[i] += (tg[i] - st.camT[i]) * a2;
        }
      }
      // Freie Sicht auf den Piloten: Kamera so weit anheben, bis kein Gelände dazwischen liegt
      const ez0 = Math.max(st.camE[2], c.ground(st.camE[0], st.camE[1]) + Math.max(3, 8 * sk));
      let lift = 0;
      while (lift < 500 * sk * D && !c.los(st.camE[0], st.camE[1], ez0 + lift, st.camT[0], st.camT[1], Math.max(st.camT[2], gCur + Math.max(1.5, 3 * sk)), Math.max(2, 6 * sk))) lift += Math.max(2, 12 * sk) * D;
      st.camLift += (lift - st.camLift) * (c.dtc ? 1 - Math.exp(-c.dtc / 350) : 1);
      const dist = Math.hypot(e[0] - st.camE[0], e[1] - st.camE[1], e[2] - st.camE[2]);
      return {
        eye: [st.camE[0], st.camE[1], ez0 + st.camLift],
        target: st.camT.slice(),
        fov: 0.95,
        near: Math.max(0.5, 5 * sk),
        far: 120000,
        sky: [0.6, 0.77, 0.93],
        fog: 0.00003,
        needDet: true,
        unruhig: sprung ? false : dist > 2 || Math.abs(lift - st.camLift) > 1, // Kamera ist noch unterwegs: auch in der Pause weiter nachführen
        D,
      };
    },
  };

  /* ---------------------------------------------------------------- Kameras am Boden (3.108.1)
     Für Sportarten am Boden (Ski Alpin): Kamera3D.boden. Alles in echten Metern (x Ost, y Nord, z Höhe), nur Rechnung. Kontext c: cur (Position des Sportlers auf dem Boden bzw. am Seil), ground(x, y),
     tn (ms), dtc (ms seit dem letzten Bild), heading(t, w), at(t), zoom, speed, playing. Ergebnis wie bei den anderen Kameras ({eye, target, fov, near, far, needDet, …}), aber mit Gewähr:
       1. Die Kamera liegt über dem Gelände an ihrer Position (und im Umkreis von 2,5 m) um mindestens den Sicherheitsabstand.
       2. Die Sichtlinie Kamera → Kopf des Sportlers ist frei (Strahl über das Höhenfeld in Schritten von höchstens 3 m, bis 4,5 km Entfernung).
     Verletzt die Wunschposition eine der beiden, wird zuerst die Kamera angehoben, dann (wenn dafür mehr als die zulässige Anhebung nötig wäre) näher herangezogen, zuletzt von schräg oben gesehen.
     Das Nachführen (weich) geschieht vor der letzten Prüfung; die letzte Prüfung hebt nur an (stetig), darum springt das Bild nicht. */
  const RING = 2.5, // m: auch das Gelände in diesem Umkreis der Kamera zählt
    KOPF = 1.4; // m: Zielpunkt über dem Boden des Sportlers (Kopf)
  const gmax = (g, x, y, rad) => {
    let m = g(x, y);
    for (let k = 0; k < 8; k++) {
      const a = (k * Math.PI) / 4;
      m = Math.max(m, g(x + Math.cos(a) * rad, y + Math.sin(a) * rad));
    }
    return m;
  };
  /** Nötige senkrechte Anhebung der Kamera e, damit die Sicht e → t über das Gelände frei ist (0 = frei). marg: Abstand zum Gelände entlang der Sicht (läuft zum Ziel hin aus). */
  function anhebung(g, e, t, marg) {
    const dx = t[0] - e[0],
      dy = t[1] - e[1],
      dz = t[2] - e[2],
      d = Math.max(1, Math.hypot(dx, dy, dz)),
      n = Math.max(8, Math.min(1500, Math.ceil(d / 3))),
      mg = marg + 0.0006 * d, // bei großer Entfernung gröber abgetastet: etwas mehr Abstand
      end = Math.max(0.5, 1 - 4 / d);
    let L = 0;
    for (let k = 1; k <= n; k++) {
      const u = (k / n) * end,
        need = g(e[0] + dx * u, e[1] + dy * u) + Math.min(mg, 0.1 * (1 - u) * d) - (e[2] + dz * u); // Abstand zum Gelände: marg, zum Ziel hin höchstens 10 % der Entfernung zum Ziel
      if (need > 0) L = Math.max(L, need / (1 - u));
    }
    return L;
  }
  /** Wunschposition e prüfen und korrigieren. o: {min (Höhe über Gelände), marg (Abstand der Sicht zum Gelände), pull (näher heranziehen erlaubt)}. Ergebnis {eye, lift, f (Faktor des Heranziehens)}. */
  function sicher(c, e, t, o) {
    const g = c.ground,
      fix = p => [p[0], p[1], Math.max(p[2], gmax(g, p[0], p[1], RING) + o.min)],
      dh = Math.hypot(e[0] - t[0], e[1] - t[1]);
    let best = null;
    for (const f of o.pull === false ? [1] : [1, 0.8, 0.62, 0.46, 0.33, 0.2]) {
      const p = fix([t[0] + (e[0] - t[0]) * f, t[1] + (e[1] - t[1]) * f, e[2]]),
        L = anhebung(g, p, t, o.marg),
        lim = Math.max(6, 0.8 * dh * f);
      if (!best || L < best.L) best = {p, L, f};
      if (L <= lim) {
        best = {p, L, f};
        break;
      }
    }
    const eye = best.p.slice();
    eye[2] += best.L > 0 ? best.L + 0.25 : 0;
    return {eye, lift: best.L, f: best.f};
  }
  /** Weich nachführen: Zeitkonstanten kürzer bei schneller Wiedergabe (sp = Sekunden der Aufzeichnung je Sekunde). */
  function folgen(st, e, tg, dtc, sp, tE, tT) {
    if (!st.camE) {
      st.camE = e.slice();
      st.camT = tg.slice();
      return true;
    }
    const k = Math.max(1, sp / 4),
      a1 = 1 - Math.exp(-dtc / (tE / k)),
      a2 = 1 - Math.exp(-dtc / (tT / k));
    for (let i = 0; i < 3; i++) {
      st.camE[i] += (e[i] - st.camE[i]) * a1;
      st.camT[i] += (tg[i] - st.camT[i]) * a2;
    }
    return false;
  }
  /** Letzte Prüfung der nachgeführten Kamera (nur anheben) und Ergebnis mit Near-Plane aus dem Abstand zum Gelände. */
  function ergebnis(st, c, o) {
    const g = c.ground,
      head = [c.cur[0], c.cur[1], Math.max(c.cur[2], g(c.cur[0], c.cur[1])) + KOPF],
      ez = Math.max(st.camE[2], gmax(g, st.camE[0], st.camE[1], RING) + o.min),
      p = [st.camE[0], st.camE[1], ez],
      L = anhebung(g, p, head, o.marg);
    p[2] += L > 0 ? L + 0.25 : 0;
    const frei = p[2] - gmax(g, p[0], p[1], RING);
    return {
      eye: p,
      target: st.camT.slice(),
      fov: o.fov || 0.95,
      near: Math.max(0.08, Math.min(o.nearMax || 3, 0.3 * frei)),
      far: o.far || 60000,
      needDet: o.needDet !== false,
      lift: L,
      frei,
      head,
    };
  }
  const klem = (v, a, b) => Math.max(a, Math.min(b, v));
  /* halbes Fenster (ms der Aufzeichnung) für die Fahrtrichtung: je schneller die Wiedergabe, desto mehr wird geglättet */
  const fenster = sp => klem((sp || 1) * 120, 4000, 12000);
  const Boden = {
    SHOT,
    SHOTS: ["chase", "side", "pass", "slope"], // Verfolger, Seite, Vorbeifahrt, Hang von oben; in Liften außerdem „lift“ (Ausblick) und „chase“
    MIN: {chase: 2.2, side: 1.8, pass: 1.6, slope: 6, orbit: 6, lift: 1.5}, // Sicherheitsabstand der Kamera zum Gelände (m)
    MARG: 1.0, // Abstand der Sichtlinie zum Gelände (m)
    KOPF,
    RING,
    gmax,
    anhebung,
    sicher,
    neu: () => Object.assign(Kamera3D.neu(), {fahrt: 0, orbR: 0}),
    /** Rahmen der Figur am Boden: Fahrtrichtung hdg (rad, 0 = Nord, im Uhrzeigersinn). Hoch-Vektor aus der Geländenormalen (zu 85 %) und der Senkrechten, Vorwärts-Vektor in der Fahrtrichtung entlang des Hangs. */
    figurRahmen(g, cur, hdg, d) {
      d = d || 2.5;
      const gx = (g(cur[0] + d, cur[1]) - g(cur[0] - d, cur[1])) / (2 * d),
        gy = (g(cur[0], cur[1] + d) - g(cur[0], cur[1] - d)) / (2 * d),
        nl = Math.hypot(gx, gy, 1),
        N = [-gx / nl, -gy / nl, 1 / nl],
        U0 = [N[0] * 0.85, N[1] * 0.85, N[2] * 0.85 + 0.15],
        ul = Math.hypot(U0[0], U0[1], U0[2]),
        U = [U0[0] / ul, U0[1] / ul, U0[2] / ul],
        H = [Math.sin(hdg), Math.cos(hdg), 0],
        hu = H[0] * U[0] + H[1] * U[1],
        F0 = [H[0] - U[0] * hu, H[1] - U[1] * hu, -U[2] * hu],
        fl = Math.hypot(F0[0], F0[1], F0[2]) || 1,
        F = [F0[0] / fl, F0[1] / fl, F0[2] / fl],
        R = [F[1] * U[2] - F[2] * U[1], F[2] * U[0] - F[0] * U[2], F[0] * U[1] - F[1] * U[0]];
      return {N, U, F, R, neigung: Math.atan2(F[2], Math.hypot(F[0], F[1])), quer: Math.atan2(R[2], Math.hypot(R[0], R[1]))};
    },

    /* Umkreisen: wie Kamera3D.orbit (Kugel um den ganzen Tag, ab Zoom 1,15 folgt sie dem Sportler), in echten Metern, mit Mindestneigung (Mindesthöhe über Grund), Sicht auf den Sportler und auf die Mitte.
       c: wie bei orbit, aber ohne zex/minZ: cx, cy, midZ (echt), sphR (echt), yaw, pitch, W, H, span. */
    orbit(st, c) {
      const g = c.ground,
        fol = klem((c.zoom - 1.15) / 0.9, 0, 1),
        t0 = [c.cx + (c.cur[0] - c.cx) * fol, c.cy + (c.cur[1] - c.cy) * fol],
        tz = (c.midZ + (c.cur[2] - c.midZ) * fol),
        target = [t0[0], t0[1], Math.max(tz, g(t0[0], t0[1]) + 2)],
        hf = 2 * Math.atan((Math.tan(0.4) * c.W) / c.H),
        r0 = ((c.sphR / Math.sin(Math.min(0.8, hf) / 2)) * 1.05) / c.zoom,
        head = [c.cur[0], c.cur[1], Math.max(c.cur[2], g(c.cur[0], c.cur[1])) + KOPF],
        eyeAt = (pe, r) => [target[0] + r * Math.sin(c.yaw) * Math.cos(pe), target[1] - r * Math.cos(c.yaw) * Math.cos(pe), target[2] + r * Math.sin(pe)],
        min = () => Math.max(Boden.MIN.orbit, r0 * 0.004),
        marg = Math.max(Boden.MARG, r0 * 0.002);
      let r = r0,
        pe = Math.max(0.2, c.pitch),
        e = null,
        ok = false;
      // Reihenfolge: erst steiler blicken (bis 57°), dann etwas näher heranrücken, zuletzt bis fast senkrecht von oben
      for (const [rr, lim] of [[0, 1.0], [1, 1.0], [2, 1.0], [0, 1.45], [1, 1.45], [2, 1.45], [3, 1.45], [4, 1.45], [5, 1.45]]) {
        r = r0 * Math.pow(0.8, rr);
        pe = Math.max(0.2, c.pitch);
        for (let it = 0; it < 40 && !ok; it++) {
          e = eyeAt(pe, r);
          const hoch = e[2] >= gmax(g, e[0], e[1], RING) + min();
          if (hoch && anhebung(g, e, head, marg) === 0 && anhebung(g, e, target, marg) === 0) ok = true;
          else if (pe >= lim) break;
          else pe = Math.min(lim, pe + 0.07);
        }
        if (ok) break;
      }
      const had = st.orbP !== null && st.orbR > 0,
        gl = c.playing && had && c.dtf ? 1 - Math.exp(-c.dtf / 300) : 1;
      st.orbR = had ? st.orbR + (r - st.orbR) * gl : r;
      st.orbP = had ? st.orbP + (pe - st.orbP) * gl : pe;
      let eye = eyeAt(st.orbP, st.orbR);
      // letzte Prüfung (nur anheben): die Glättung darf nie in den Berg führen
      eye[2] = Math.max(eye[2], gmax(g, eye[0], eye[1], RING) + min());
      const L = Math.max(anhebung(g, eye, head, marg), anhebung(g, eye, target, marg));
      eye[2] += L > 0 ? L + 0.25 : 0;
      const frei = eye[2] - gmax(g, eye[0], eye[1], RING);
      return {eye, target, fov: 0.8, near: Math.max(0.5, Math.min(r0 * 0.02, 0.3 * frei)), far: r0 * 14 + 40000, needDet: c.zoom > 2.5, r, lift: L, frei, head};
    },

    /* Verfolger: niedrig hinter dem Sportler (Fahrtrichtung aus dem Verlauf), die Kamera folgt dem Gelände (Höhe über dem Boden an ihrer Stelle). */
    chase(st, c) {
      const h = c.heading(c.tn, fenster(c.speed));
      if (h !== null) st.hdg = h;
      const g = c.ground,
        fx = Math.sin(st.hdg),
        fy = Math.cos(st.hdg),
        Z = klem(1 / c.zoom, 0.35, 3),
        back = 13 * Z,
        e0 = [c.cur[0] - fx * back, c.cur[1] - fy * back],
        ahead = [c.cur[0] + fx * 6, c.cur[1] + fy * 6],
        cz = c.cur[2],
        // am Seil (Lift) hängt die Kamera nicht unter der Kabine
        e = [e0[0], e0[1], Math.max(g(e0[0], e0[1]) + 3.4 * Z, cz + 2.4 * Z)],
        tg = [ahead[0], ahead[1], (cz + 1.1 + Math.max(g(ahead[0], ahead[1]), cz - 6) + 1.0) / 2],
        head = [c.cur[0], c.cur[1], cz + KOPF],
        s = sicher(c, e, head, {min: Boden.MIN.chase, marg: Boden.MARG, pull: true});
      folgen(st, s.eye, tg, c.dtc, c.playing ? c.speed : 1, 500, 300);
      return ergebnis(st, c, {min: Boden.MIN.chase, marg: Boden.MARG});
    },

    /* Skifahrer-Sicht: Auge am Sportler (Augenhöhe über dem Boden), Blick in Fahrtrichtung, Nick folgt dem Hang. Kurs/Nick/Rollen kommen als Ziel; die Seite führt sie nach. */
    pilot(c) {
      const g = c.ground,
        auge = c.auge || 1.7,
        eye = [c.cur[0], c.cur[1], Math.max(c.cur[2], g(c.cur[0], c.cur[1])) + auge];
      return {eye, auge};
    },

    /* Kino am Boden: Verfolger niedrig, Seite, Vorbeifahrt (feste Kamera vorn am Rand), Hang von oben, im Lift Ausblick und Blick auf die Kabine. */
    cine(st, c) {
      st.camClock += c.dtc;
      const g = c.ground,
        sp = Math.max(1, c.playing ? c.speed : 1),
        k = Math.floor(st.camClock / SHOT),
        imLift = !!c.imLift,
        kind = imLift ? ["lift", "chase", "tal"][k % 3] : Boden.SHOTS[k % Boden.SHOTS.length],
        h = c.heading(c.tn, fenster(c.speed));
      if (h !== null) st.hdg = h;
      const fx = Math.sin(st.hdg),
        fy = Math.cos(st.hdg),
        rx = fy,
        ry = -fx,
        Z = klem((1 + Math.min(sp, 300) / 150) / c.zoom, 0.4, 3.5),
        P = c.cur,
        head = [P[0], P[1], P[2] + KOPF];
      if (k !== st.camK) {
        st.camK = k;
        const A = c.at(c.tn + 2500 + 600 * Math.min(sp, 30)),
          sd = k % 2 ? 1 : -1;
        st.camAnchor = [A[0] + rx * 7 * Z * sd, A[1] + ry * 7 * Z * sd, 0];
      }
      st.shot = kind;
      const gz = (x, y, dz) => g(x, y) + dz;
      let e, tg;
      if (kind === "side") {
        const sd = k % 2 ? 1 : -1;
        e = [P[0] + rx * 16 * Z * sd - fx * 3, P[1] + ry * 16 * Z * sd - fy * 3];
        e[2] = Math.max(gz(e[0], e[1], 2.0 * Z), P[2] + 1.0);
        tg = [P[0] + fx * 4, P[1] + fy * 4, P[2] + 1.0];
      } else if (kind === "pass") {
        e = [st.camAnchor[0], st.camAnchor[1], gz(st.camAnchor[0], st.camAnchor[1], 1.7)];
        tg = [P[0], P[1], P[2] + 1.0];
      } else if (kind === "slope") {
        const bx = P[0] - fx * 26 * Z,
          by = P[1] - fy * 26 * Z;
        e = [bx, by, Math.max(gz(bx, by, 22 * Z), P[2] + 18 * Z)];
        tg = [P[0] + fx * 12, P[1] + fy * 12, P[2]];
      } else if (kind === "tal") {
        // Blick zurück ins Tal (gegen die Fahrtrichtung, leicht nach unten), ruhig
        const a = st.hdg + Math.PI + (k % 2 ? 0.35 : -0.35);
        e = [P[0], P[1], P[2] + 1.6];
        tg = [P[0] + Math.sin(a) * 60, P[1] + Math.cos(a) * 60, Math.min(P[2], g(P[0] + Math.sin(a) * 60, P[1] + Math.cos(a) * 60)) + 10];
      } else if (kind === "lift") {
        // Ausblick aus der Kabine: halb zur Seite ins Tal, leicht nach unten
        const a = st.hdg + (k % 4 < 2 ? 0.95 : -0.95);
        e = [P[0], P[1], P[2] + 1.6];
        tg = [P[0] + Math.sin(a) * 40, P[1] + Math.cos(a) * 40, Math.min(P[2], g(P[0] + Math.sin(a) * 40, P[1] + Math.cos(a) * 40)) + 6];
      } else {
        const bx = P[0] - fx * 12 * Z,
          by = P[1] - fy * 12 * Z;
        e = [bx, by, Math.max(gz(bx, by, 3.0 * Z), P[2] + 2.4 * Z)];
        tg = [P[0] + fx * 6, P[1] + fy * 6, P[2] + 1.0];
      }
      const mn = Boden.MIN[kind === "chase" ? "chase" : kind] || 1.5, // „tal“ wie „lift“
        s = kind === "lift" || kind === "tal" ? {eye: [e[0], e[1], e[2]], lift: 0} : sicher(c, e, head, {min: mn, marg: Boden.MARG, pull: kind !== "pass"}),
        neu = folgen(st, s.eye, tg, c.dtc, sp, 700, 400);
      const R = ergebnis(st, c, {min: mn, marg: Boden.MARG, fov: kind === "lift" || kind === "tal" ? 1.1 : 0.95});
      R.unruhig = neu ? false : Math.hypot(s.eye[0] - st.camE[0], s.eye[1] - st.camE[1], s.eye[2] - st.camE[2]) > 1.5 || R.lift > 0.5;
      R.kind = kind;
      return R;
    },
  };
  Kamera3D.boden = Boden;

  root.AnsichtVollbild = AnsichtVollbild;
  root.Kamera3D = Kamera3D;
})(typeof window !== "undefined" ? window : globalThis);
