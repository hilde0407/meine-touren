/* =====================  3.107.0 Bausteine für 3D-Ansichten (Gleitschirmflug und Ski-Tagesübersicht)  =====================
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

  /* ---------------------------------------------------------------- Kamera am Boden (3.108.1, ab 3.110.0 nur noch Umkreisen)
     Für Ansichten am Boden (Ski-Tagesübersicht): Kamera3D.boden.orbit. Alles in echten Metern (x Ost, y Nord, z Höhe), nur Rechnung. Ergebnis wie bei den anderen Kameras ({eye, target, fov, near, far, needDet, …}), aber mit Gewähr:
       1. Die Kamera liegt über dem Gelände an ihrer Position (und im Umkreis von 2,5 m) um mindestens den Sicherheitsabstand.
       2. Die Sichtlinie Kamera → Ziel ist frei (Strahl über das Höhenfeld in Schritten von höchstens 3 m).
     Verletzt die Wunschposition eine der beiden, wird die Kamera zuerst steiler gestellt (bis fast senkrecht von oben), dann näher herangezogen. */
  const RING = 2.5; // m: auch das Gelände in diesem Umkreis der Kamera zählt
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
  const Boden = {
    MIN: {orbit: 6}, // Sicherheitsabstand der Kamera zum Gelände (m)
    MARG: 1.0, // Abstand der Sichtlinie zum Gelände (m)
    RING,
    gmax,
    anhebung,
    /* Umkreisen um ein Blickziel mit Sichtgewähr. c: ground(x, y), target [x, y, z] (echte Meter), r (Abstand), yaw (Kamera steht auf der Seite (sin yaw, −cos yaw) des Ziels), pitch (Blickwinkel über dem Horizont).
       Reihenfolge, wenn die Wunschlage verletzt ist: erst steiler blicken (bis 57°), dann etwas näher heranrücken, zuletzt bis fast senkrecht von oben. Ergebnis {eye, target, fov, near, far, needDet, r, lift, frei}. */
    orbit(c) {
      const g = c.ground,
        target = c.target.slice(),
        r0 = c.r,
        eyeAt = (pe, r) => [target[0] + r * Math.sin(c.yaw) * Math.cos(pe), target[1] - r * Math.cos(c.yaw) * Math.cos(pe), target[2] + r * Math.sin(pe)],
        min = () => Math.max(Boden.MIN.orbit, r0 * 0.004),
        marg = Math.max(Boden.MARG, r0 * 0.002);
      let r = r0,
        pe = Math.max(0.2, c.pitch),
        e = null,
        ok = false;
      for (const [rr, lim] of [[0, 1.0], [1, 1.0], [2, 1.0], [0, 1.45], [1, 1.45], [2, 1.45], [3, 1.45], [4, 1.45], [5, 1.45]]) {
        r = r0 * Math.pow(0.8, rr);
        pe = Math.max(0.2, c.pitch);
        for (let it = 0; it < 40 && !ok; it++) {
          e = eyeAt(pe, r);
          if (e[2] >= gmax(g, e[0], e[1], RING) + min() && anhebung(g, e, target, marg) === 0) ok = true;
          else if (pe >= lim) break;
          else pe = Math.min(lim, pe + 0.07);
        }
        if (ok) break;
      }
      const eye = eyeAt(pe, r);
      // letzte Prüfung (nur anheben): nie in den Berg
      eye[2] = Math.max(eye[2], gmax(g, eye[0], eye[1], RING) + min());
      const L = anhebung(g, eye, target, marg);
      eye[2] += L > 0 ? L + 0.25 : 0;
      const frei = eye[2] - gmax(g, eye[0], eye[1], RING);
      return {eye, target, fov: 0.8, near: Math.max(0.5, Math.min(r0 * 0.02, 0.3 * frei)), far: r0 * 14 + 40000, needDet: r0 < 3000, r, lift: L, frei};
    },
  };
  Kamera3D.boden = Boden;

  root.AnsichtVollbild = AnsichtVollbild;
  root.Kamera3D = Kamera3D;
})(typeof window !== "undefined" ? window : globalThis);
