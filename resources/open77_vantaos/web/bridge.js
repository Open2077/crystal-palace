// Outside the game (the offline preview in tests/, or a plain browser) there is
// no bridge: the preview's parent provides a mock server, otherwise a local
// stand-in makes this page its own operator with nothing behind it.
if (!window.Open77) {
  if (window.parent !== window && window.parent.VantaMock) {
    window.Open77 = window.parent.VantaMock.bridge(window);
  } else {
    window.Open77 = (function () {
      const handlers = {};
      const fire = (n, p) => (handlers[n] || []).forEach((h) => h(p));
      return {
        on(n, h) { (handlers[n] = handlers[n] || []).push(h); return () => {}; },
        emit(n) {
          if (n !== "os:ready") return;
          setTimeout(() => {
            fire("os:hello", { me: 1, name: "local" });
            fire("os:ctl", { op: 1, name: "LOCAL", reqs: [], idleMs: 15000, now: 0 });
            fire("os:snap", { d: JSON.stringify({ rev: 0, now: 100000, unix: Date.now() / 1000,
              doc: { sys: { power: true, bootAt: 0, vault: false, log: true, clock: 1 }, wm: { z: 0, focus: "", wins: {} }, app: {}, hack: { st: "idle", id: 0 } } }) });
          }, 50);
        },
      };
    })();
  }
}
