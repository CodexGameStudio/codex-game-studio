import assert from 'node:assert/strict';
import './logic.js';

const { initial, total, step } = globalThis.Driftlight;
const up = 'ArrowUp', right = 'ArrowRight', down = 'ArrowDown', left = 'ArrowLeft';
const move = (state, ...keys) => keys.reduce(step, state);

const start = initial();
assert.deepEqual(step(start, left), { ...start, event: 'blocked' });
const light = move(start, up, up, up, right);
assert.equal(light.lights.length, 1);
assert.deepEqual(step(light, down), { ...light, event: 'blocked' });
assert.deepEqual(move(light, left, right).lights, light.lights);
const harbor = move(start, up, up, up, up, right, right, right, right, right);
assert.deepEqual(step(harbor, right), { ...harbor, event: 'locked' });

// Independently search the map to verify the goal is reachable and the par is correct.
const queue = [start], seen = new Set();
let winner;
for (const state of queue) {
  if (state.won) { winner = state; break; }
  const key = [state.x, state.y, ...state.lights.slice().sort()].join('.');
  if (seen.has(key)) continue;
  seen.add(key);
  for (const direction of [up, right, down, left]) queue.push(step(state, direction));
}
assert.ok(winner, 'The lighthouse must be reachable');
assert.equal(winner.moves, 18);
assert.equal(winner.lights.length, total);
assert.deepEqual(step(winner, down), winner);
assert.deepEqual(step(winner, 'r'), initial());
assert.deepEqual(start, initial(), 'Earlier states stay unchanged');
console.log('PASS Driftlight logic: boundaries, rocks, pickups, locked harbor, shortest route, win and reset.');
