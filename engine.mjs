// Contract Chaos • fixed-step simulation, shared unchanged with Yuki.
// Positions are sixteenths of a tile. Only input characters cross the trust boundary.
export const lists = [
  ["Collect", "Deliver", "Rescue", "Guard", "Heist"],
  [
    "Chicken",
    "Fridge",
    "Dino egg",
    "Keycard",
    "Teddy",
    "Apple",
    "Milk",
    "Parcel",
    "Battery",
    "Banana",
  ],
  [
    "Supermarket",
    "Hospital",
    "School",
    "Airport",
    "Museum",
    "Aquarium",
    "Construction",
    "Office",
    "Kitchen",
    "Warehouse",
  ],
  [
    "T-Rex",
    "Cart",
    "Statue",
    "Mimic",
    "Guard",
    "Ghost",
    "Hen",
    "Double",
    "Vacuum",
    "Lift",
  ],
  ["Normal", "Ice", "Blackout", "Reversal", "Meteors", "Overtime"],
];
export const powers = [
  "Freeze",
  "Scanner",
  "Debug",
  "Barrier",
  "Rewind",
  "Bonus",
  "Shield",
];
export const perks = [
  "Running shoes",
  "Magnet",
  "Bubble wrap",
  "Overtime",
  "Whisperer",
  "Double dash",
  "Energy drink",
  "Decoy",
  "Salary rise",
  "Negotiator",
];
export const hints = [
  "Move faster",
  "Grab from further away",
  "One extra heart",
  "Five extra seconds",
  "Targets drift towards you",
  "Faster dash recharge",
  "Sprint at the start",
  "Distract nearby hunters",
  "Earn more on every clear",
  "Swap the threat next floor",
];
export const alphabet = "0123456789abcdefghijklmnopqrstuvwxyz";
export const dirs = [
  [0, 0],
  [1, 0],
  [1, 1],
  [0, 1],
  [-1, 1],
  [-1, 0],
  [-1, -1],
  [0, -1],
  [1, -1],
];
export const dist = (a, b) =>
  Math.max(Math.abs(a.x - b.x), Math.abs(a.y - b.y));
export const tile = (x, y) => Math.floor(y / 16) * 15 + Math.floor(x / 16);
export const center = (i) => ({
  x: (i % 15) * 16 + 8,
  y: Math.floor(i / 15) * 16 + 8,
});
export function contract(seed) {
  let n = seed;
  return lists
    .map((l) => {
      let k = n % l.length;
      n = Math.floor(n / l.length);
      return k;
    })
    .join("");
}
export function rarity(code) {
  let n = +code[0] + +code[4] + Math.floor(+code[3] / 3);
  return n >= 12 ? 4 : n >= 9 ? 3 : n >= 6 ? 2 : n >= 3 ? 1 : 0;
}
export function make(opts) {
  const { seed, code, floor, hero, perks: p } = opts;
  const [job, target, room, foe, mod] = code.split("").map(Number);
  let n = seed;
  const rnd = (k) => {
    n = (n * 48271) % 2147483647;
    return n % k;
  };
  const walls = [],
    items = [],
    enemies = [],
    traps = [];
  for (let i = 0; i < 165; i++) {
    let x = i % 15,
      y = Math.floor(i / 15);
    if (x % 3 === 1 && y % 3 !== 2 && x !== 7 && rnd(5) > 0) walls.push(i);
  }
  const exit = center(157);
  for (let i = 0; i < (job === 3 ? 1 : job === 1 ? 2 : job === 2 ? 3 : 4); i++)
    items.push(
      center(
        job === 3 ? 82 : [32, 42, 122, 132][i] + (rnd(2) ? 0 : i % 2 ? -1 : 1),
      ),
    );
  for (let i = 0; i < 10; i++) {
    const a = rnd(135);
    if (!walls.includes(a)) traps.push(a);
  }
  const boss = floor % 5 === 0;
  for (
    let i = 0;
    i < Math.min(4, 1 + Math.floor(floor / 3) + (boss ? 1 : 0));
    i++
  ) {
    const k = i ? (foe + i) % 10 : foe;
    enemies.push({
      ...center([7, 60, 74, 15][i]),
      k,
      big: boss && !i,
      dx: 1,
      dy: 0,
    });
  }
  const max = Math.min(1080, (mod === 5 ? 300 : 480) + 60 * p[3]);
  return {
    ...opts,
    supply:
      opts.version === 10
        ? { ...center(seed % 2 ? 78 : 86), type: seed % 3 }
        : null,
    rush: 0,
    job,
    target,
    room,
    foe,
    mod,
    boss,
    max,
    walls,
    items,
    enemies,
    traps,
    exit,
    player: { ...exit },
    t: 0,
    hp: 3 + p[2],
    damage: 0,
    dash: 0,
    skill: 0,
    active: 0,
    inv: 0,
    carry: 0,
    got: 0,
    guard: 0,
    trail: [],
    vx: 0,
    vy: 0,
    face: 7,
    done: "",
    events: [],
    boost: 0,
  };
}
export function hazard(s, i) {
  const t = s.t;
  // Telegraph each sweeping row for 1.5 seconds before impact.
  if (
    s.version === 10 &&
    (s.boss || s.floor >= 3) &&
    Math.floor(i / 15) === (((s.seed % 9) + Math.floor(t / 60) * 4) % 9) + 1 &&
    t % 60 >= 34
  )
    return t % 60 >= 52 ? 2 : 1;
  if (s.mod === 4 && (i * 17 + Math.floor(t / 32) * 7) % 29 === 0)
    return t % 32 > 23 ? 2 : 1;
  if (!s.traps.includes(i)) return 0;
  if (s.room === 4) return t % 48 > 25 ? 2 : 1;
  if (s.room === 6) return t % 36 > 27 ? 2 : 1;
  if (s.room === 8) return t > 50 ? 2 : 1;
  if (s.room === 7) return t % 50 > 40 ? 2 : 1;
  return 0;
}
function move(s, o, dx, dy, ghost = false, smash = false) {
  for (const a of ["x", "y"]) {
    let next = o[a] + (a === "x" ? dx : dy);
    if (next < 6 || next > (a === "x" ? 234 : 170)) continue;
    const i = tile(a === "x" ? next : o.x, a === "y" ? next : o.y);
    if (!ghost && s.walls.includes(i)) {
      if (!smash) continue;
      s.walls.splice(s.walls.indexOf(i), 1);
      s.events.push("CRASH!");
    }
    o[a] = next;
  }
}
export function step(s, key) {
  if (s.done) return;
  s.events = [];
  const n = alphabet.indexOf(key),
    p = s.perks,
    a = s.player,
    t = ++s.t;
  let dir = n % 9;
  if (dir && s.mod === 3 && Math.floor(t / 120) % 2) dir = ((dir + 3) % 8) + 1;
  if (dir) s.face = dir;
  for (const k of ["dash", "skill", "active", "inv", "boost"])
    if (s[k] > 0) s[k]--;
  if (n >= 18 && !s.skill) {
    s.skill = 132;
    s.active = 48;
    s.events.push(powers[s.hero]);
    if (s.hero === 3) s.barrier = { ...a };
    if (s.hero === 4) {
      Object.assign(a, s.trail[0] || a);
      s.inv = 24;
    }
    if (s.hero === 5) s.bonus = true;
  }
  const power = s.active ? s.hero : -1;
  s.trail.push({ ...a });
  if (s.trail.length > 36) s.trail.shift();
  const dash = Math.floor(n / 9) % 2 && !s.dash;
  if (dash) {
    s.dash = Math.max(10, 32 - 10 * p[5]);
    s.inv = Math.max(s.inv, 6);
    s.boost = 3;
    s.events.push("ZIP!");
  }
  let [dx, dy] = dirs[dir || (s.boost ? s.face : 0)];
  let speed =
    (dx && dy ? 3 : 4) +
    Math.min(2, p[0]) +
    (t < 60 * p[6] ? 2 : 0) +
    (s.boost ? 6 : 0);
  if (s.rush > 0) {
    speed += 2;
    s.rush--;
  }
  if (s.room === 5 && a.y > 110) speed = Math.max(2, speed - 1);
  if (s.mod === 1) {
    s.vx = Math.round((s.vx * 3 + dx * speed) / 4);
    s.vy = Math.round((s.vy * 3 + dy * speed) / 4);
    if (!dx && Math.abs(s.vx) < 3) s.vx = 0;
    if (!dy && Math.abs(s.vy) < 3) s.vy = 0;
  } else {
    s.vx = dx * speed;
    s.vy = dy * speed;
  }
  move(s, a, s.vx, s.vy, false, !!s.boost);
  if (s.room === 3 && tile(a.x, a.y) >= 60 && a.y < 111) move(s, a, 2, 0);
  if (s.supply && dist(a, s.supply) < 12) {
    const type = s.supply.type;
    if (type === 0) s.inv = Math.max(48, s.inv);
    if (type === 1) {
      s.rush = 60;
      s.dash = 0;
    }
    if (type === 2) {
      s.skill = 0;
      s.hp = Math.min(s.hp + 1, 4 + p[2]);
    }
    s.events.push(["SHIELD!", "TURBO!", "REPAIR!"][type]);
    s.supply = null;
  }
  function hurt() {
    if (s.inv || power === 6) return;
    s.damage++;
    s.inv = 21;
    s.events.push("OUCH!");
    if (--s.hp <= 0) s.done = "lost";
  }
  if (power !== 2 && hazard(s, tile(a.x, a.y)) === 2) hurt();
  if (s.job === 3) {
    if (s.items.length && dist(a, s.items[0]) < 34) s.guard++;
    if (s.guard >= 108) {
      s.items = [];
      s.got = 1;
    }
  } else {
    for (const o of [...s.items]) {
      if (p[4] && dist(a, o) < 55)
        move(s, o, Math.sign(a.x - o.x), Math.sign(a.y - o.y));
      if (s.job === 2 && t % 3 === 0 && dist(a, o) < 32)
        move(s, o, Math.sign(o.x - a.x), Math.sign(o.y - a.y));
      if (
        dist(a, o) < 14 + Math.min(20, 5 * p[1]) &&
        !(s.job === 1 && s.carry)
      ) {
        s.items.splice(s.items.indexOf(o), 1);
        s.got++;
        s.carry = 1;
        s.events.push("GOT IT!");
      }
    }
  }
  if (s.foe === 9 && t % 84 === 0)
    Object.assign(s.exit, center([32, 42, 132, 157][Math.floor(t / 84) % 4]));
  if (dist(a, s.exit) < 13) s.carry = 0;
  if (s.room === 2 && t % 100 === 0 && s.enemies.length < 6)
    s.enemies.push({ ...center(7), k: 4, dx: 1, dy: 0 });
  if (s.room === 0 || s.room === 9) {
    const cart = {
      x: (t * (s.room === 0 ? 4 : 2)) % 240,
      y: s.room === 0 ? 88 : 40,
    };
    s.cart = cart;
    if (dist(cart, a) < 12 && power !== 2) hurt();
  }
  for (const e of s.enemies) {
    if (power === 0 || power === 6 || (power === 3 && dist(s.barrier, e) < 38))
      continue;
    const b = p[7] && t % 100 < 18 ? center(82) : a;
    let x = Math.sign(b.x - e.x),
      y = Math.sign(b.y - e.y),
      d = dist(e, a);
    const [fx, fy] = dirs[s.face];
    let speed = 1 + (e.big || s.floor >= 8 ? 1 : 0);
    if (s.job === 4 && s.got) speed++;
    if (e.k === 0 && t % 60 < 14 && t >= 60) {
      if (t % 60 === 0) {
        e.dx = x;
        e.dy = y;
      }
      x = e.dx;
      y = e.dy;
      speed = 5;
    }
    if (e.k === 1) {
      if (e.x < 10 || e.x > 230) e.dx *= -1;
      x = e.dx;
      y = t % 5 ? 0 : y;
      speed = 4;
    }
    if (e.k === 2) {
      if (fx * x + fy * y < 0) continue;
      speed += 2;
    }
    if (e.k === 3 && d > 40 && !e.awake) continue;
    e.awake = true;
    if (e.k === 4 && d > 60 && !dir) continue;
    if (e.k === 6) speed += s.got;
    if (e.k === 7 && s.trail.length === 36) Object.assign(e, s.trail[0]);
    else if (e.k === 9) {
      x = Math.sign(s.exit.x - e.x);
      y = Math.sign(s.exit.y - e.y);
      if (dist(e, s.exit) < 28) {
        x = Math.sign(a.x - e.x);
        y = Math.sign(a.y - e.y);
      }
    }
    if (e.k === 8 && d < 58 && t % 2 === 0) move(s, a, -x, -y);
    if (e.k !== 7)
      move(s, e, x * speed, y * speed, e.k === 5, e.k === 0 || e.big);
    if (dist(a, e) < (e.big ? 18 : 11)) hurt();
  }
  if (!s.done && !s.items.length && dist(a, s.exit) < 13) s.done = "won";
  if (!s.done && t >= s.max) s.done = "lost";
}
export function outcome(options, keys) {
  const s = make(options);
  for (const key of keys) {
    if (s.done) throw Error("finished");
    step(s, key);
  }
  return {
    done: s.done,
    t: s.t,
    damage: s.damage,
    got: s.got,
    bonus: !!s.bonus,
  };
}
