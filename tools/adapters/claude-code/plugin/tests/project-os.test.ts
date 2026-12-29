// The project-os plugin's three behaviours (project-os-dev FEAT-0041,
// TASK-0200 to TASK-0202).
//
// Run with `claude plugin test tools/adapters/claude-code/plugin`. The test's
// own hooks stand for the world beneath the plugin: `process.run` answers the
// repo's scripts (git, the routing hint, the validator, the marker writer) and
// records each call; `fs.read` is the repo's .claude/settings.json; and
// `session.*` are the session's root, id and model.

import type { On } from 'claude-code'
import { describe, expect, mock, test } from 'claude-code/testing'
import { honoursPin, isPlain, keptGoing, lineText, modelKey, parseHint, parseSegment, parseValidator, stillRunning, takeSegments } from '../hooks/register.ts'

const ROOT = '/repo'
const HINT_DOING = "project-os: focus item FEAT-0157 is 'doing', phase PHASE-046 (execution): work over about two minutes goes to a background helper with the note's path (code to 'implementer', close-out to 'closer', bulk reading to 'scout'); then end your turn. Do a small change here, and check what comes back. New work outside it gets its note first; a multi-item scaffold or an ambiguous ask goes to the 'planner'."
const VALIDATOR = 'ERROR [ITEM-STATUS] TASK-1 drift\nERROR [LINK] x\nERROR [REVIEW-STALE] ADR-1 is accepted\nWARN  [REVIEW-STALE] ADR-2 is accepted\nvalidate-docs: FAIL (notes: FAIL)\n'

type World = {
  runs: string[][]
  /** The fingerprints git hands out, in order; the last one repeats. */
  prints: string[]
  hint: string
  validator: string | undefined
  settings: string | undefined
  model: string
  /** What test-status.py --segment prints, in order; the last one repeats.
   *  undefined stands for a script that failed. */
  segments: (string | undefined)[]
  /** What estimate.py --segment prints, like `segments`. */
  estimates: string[]
  /** Whether estimate.py --finish fails, as on a timeout. */
  finishFails: boolean
  /** Whether asking for the session's root fails. */
  rootFails: boolean
  /** What the settings Stop hooks answer. */
  stop: Record<string, unknown>
  /** The time limit each estimate.py run was given. */
  estimateLimits: unknown[]
  /** How long a tool call takes, in ms. */
  toolMs: number
  /** Whether the world draws an empty band beneath the plugin, as the engine
   *  does; a test that draws its own beneath turns it off. */
  band: boolean
  /** The clock, in Unix seconds. */
  now: number
  /** How long estimate.py --watch takes, in ms. */
  watchMs: number
  /** Which estimate.py writes finished, in order. */
  written: string[]
  /** Whether asking for the session's model fails. */
  modelFails: boolean
}

function world(on: On, w: Partial<World> = {}): World {
  const s: World = {
    runs: [], prints: ['all-1\ndocs-1\n'], hint: HINT_DOING, validator: VALIDATOR,
    settings: '{"model": "claude-opus-5-5"}', model: 'claude-opus-5-5', segments: [''], estimates: [''], finishFails: false, rootFails: false, stop: {}, estimateLimits: [], toolMs: 0, band: true, now: 1000, watchMs: 0, written: [], modelFails: false, ...w,
  }
  on('session.root', () => {
    if (s.rootFails) throw new Error('no root')
    return { value: ROOT }
  })
  on('session.id', () => ({ value: 's-1' }))
  on('session.model', () => {
    if (s.modelFails) throw new Error('no model')
    return { value: s.model }
  })
  on('clock.now', () => ({ value: s.now * 1000 }))
  on('session.state', ($, e) => ({ status: e.status }))
  on('turn.complete', () => ({ text: 'ended' }))
  on('fs.read', ($, e, next) => {
    if (e.path !== `${ROOT}/.claude/settings.json`) return next(e)
    if (s.settings === undefined) throw new Error('ENOENT')
    return { value: s.settings }
  })
  on('process.run', async ($, e) => {
    const argv = [...e.argv]
    s.runs.push(argv)
    const ok = (stdout: string, exitCode = 0) => ({ value: { exitCode, stdout, stderr: '', isStdoutTruncated: false, isStderrTruncated: false } })
    if (argv[1]?.endsWith('/hooks/shared/fingerprint.sh')) {
      const next = s.prints.length > 1 ? s.prints.shift()! : s.prints[0]!
      return next === 'not-a-repo' ? ok('', 3) : ok(next)
    }
    if (argv[1] === '-c' && argv[2]?.includes('session_marker')) return ok('')
    if (argv[1]?.endsWith('model-routing-hint.sh')) return ok(s.hint)
    if (argv[1] === 'tools/scripts/test-status.py') {
      const next = s.segments.length > 1 ? s.segments.shift() : s.segments[0]
      return next === undefined ? ok('', 2) : ok(next ? `${next}\n` : '')
    }
    if (argv[1] === 'tools/scripts/estimate.py') {
      s.estimateLimits.push((e as any).timeoutMs ?? (e as any).init?.timeoutMs)
      if (argv[2] === '--watch') {
        if (s.watchMs) await new Promise(r => setTimeout(r, s.watchMs))
        s.written.push('watch')
        return ok('')
      }
      if (argv[2] === '--finish') {
        s.written.push('finish')
        if (s.finishFails) throw new Error('timed out')
        s.estimates = ['']
        return ok('')
      }
      const next = s.estimates.length > 1 ? s.estimates.shift()! : s.estimates[0]!
      return ok(next ? `${next}\n` : '')
    }
    if (argv[1] === 'tools/scripts/validate-docs.sh') {
      if (s.validator === undefined) throw new Error('timed out')
      return ok(s.validator, 1)
    }
    return ok('')
  })
  on('classic.Stop', () => s.stop)
  on('tool.call', async () => {
    if (s.toolMs) await new Promise(r => setTimeout(r, s.toolMs))
    return { result: 'ran' }
  })
  on('session.start', ($, e) => ({ cwd: e.cwd }))
  on('turn.start', ($, e) => ({ turnId: e.turnId }))
  if (s.band) {
    on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
      const { Box } = $.ui.resolve(e)
      return h(Box, {})
    })
  }
  return s
}

const markers = (w: World) => w.runs.filter(r => r[1] === '-c' && r[2]?.includes('session_marker'))
const segmentRuns = (w: World) => w.runs.filter(r => r[1] === 'tools/scripts/test-status.py').length
const hintRuns = (w: World) => w.runs.filter(r => r[1]?.endsWith('model-routing-hint.sh')).length
const sed = ($: any) => $.tool.call({ tool: 'Bash', input: { command: "sed -i '' s/a/b/ notes.md" } } as any)

/** Lets the plugin's background work (never awaited by a hook) finish. */
const settle = () => new Promise(r => setTimeout(r, 30))

const BAND = {
  component: 'AbovePrompt' as const,
  props: { hasSurvey: false, isWorking: false, maxRows: 10, bodyColumns: 120, scroll: { bodyRows: 9, offset: 0 }, view: {} } as any,
}

describe('a file changed from the shell counts as a write (TASK-0200)', () => {
  test('a turn that changes the working tree leaves the marker, for this session', async ($, on) => {
    const w = world(on, { prints: ['all-1\ndocs-1\n', 'all-2\ndocs-1\n'] })
    await $.turn.start({ text: 'sed it', turnId: 't-1' })
    await sed($)
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    expect(markers(w)).toHaveLength(1)
    expect(markers(w)[0]).toContain('s-1')
    expect(markers(w)[0]!.some(a => a.endsWith('/hooks/shared/session-marker.sh'))).toBe(true)
  })

  test('a turn that ran no tool leaves no marker, even when the tree changed under it', async ($, on) => {
    // Another session or the person changed a file while this turn only answered.
    const w = world(on, { prints: ['all-1\ndocs-1\n', 'all-2\ndocs-1\n'] })
    await $.turn.start({ text: 'what is HC-006?', turnId: 't-1' })
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    expect(markers(w)).toHaveLength(0)
  })

  test('the fingerprint is the shared script, run from the session root', async ($, on) => {
    const w = world(on)
    await $.turn.start({ text: 'x', turnId: 't-1' })
    await settle()
    expect(w.runs.some(r => r[0] === 'bash' && r[1]!.endsWith('/hooks/shared/fingerprint.sh'))).toBe(true)
  })

  test('a turn that only reads leaves no marker', async ($, on) => {
    const w = world(on, { prints: ['all-1\ndocs-1\n', 'all-1\ndocs-1\n'] })
    await $.turn.start({ text: 'look', turnId: 't-1' })
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    expect(markers(w)).toHaveLength(0)
  })

  test('outside a git repository nothing is written and the stop goes on', async ($, on) => {
    const w = world(on, { prints: ['not-a-repo'] })
    await $.turn.start({ text: 'x', turnId: 't-1' })
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    expect(markers(w)).toHaveLength(0)
  })

  test("a subagent's turn does not reset the baseline", async ($, on) => {
    const w = world(on, { prints: ['all-1\ndocs-1\n', 'all-2\ndocs-1\n'] })
    await $.turn.start({ text: 'main', turnId: 't-1' })
    await $.turn.start({ text: 'sub', turnId: 't-2', agentId: 'agent-1' })
    await sed($)
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    expect(markers(w)).toHaveLength(1)
  })
})

describe('the session runs on the pinned model (TASK-0201)', () => {
  test('model names compare in one spelling', () => {
    expect(modelKey('claude-opus-5-5')).toBe('opus-5-5')
    expect(modelKey('Claude Opus 5.5')).toBe('opus-5-5')
    expect(modelKey('claude-sonnet-5-5-20261001')).toBe('sonnet-5-5')
    expect(honoursPin('claude-opus-5-5', 'opus')).toBe(true)
    expect(honoursPin('claude-sonnet-5-5', 'opus')).toBe(false)
    expect(honoursPin('claude-opus-5-5[1m]', 'claude-opus-5-5')).toBe(true)
    expect(honoursPin('claude-opus-5', 'claude-opus-5-5')).toBe(false)
  })

  test('a context suffix and the two aliases are read as Claude Code means them', () => {
    expect(modelKey('Opus 5.5 (1M context)')).toBe('opus-5-5')
    expect(honoursPin('Opus 5.5 (1M context)', 'claude-opus-5-5')).toBe(true)
    expect(honoursPin('claude-haiku-5-5', 'default')).toBe(true)
    expect(honoursPin('claude-sonnet-5-5', 'opusplan')).toBe(true)
    expect(honoursPin('claude-opus-5-5', 'opusplan')).toBe(true)
    expect(honoursPin('claude-haiku-5-5', 'opusplan')).toBe(false)
  })

  test('a different model draws the warning row and adds it to the context', async ($, on) => {
    world(on, { model: 'claude-sonnet-5-5' })
    on('prompt.context', () => ({ blocks: [] }))
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const row = await ui.find({ type: 'Text', text: /This session runs claude-sonnet-5-5; this repo pins claude-opus-5-5/ })
    expect(row).toBeDefined()
    const ctx = await $.prompt.context({ blocks: [] } as any)
    expect(ctx.blocks.some(b => b.name === 'projectOsModel' && b.text.includes('claude-sonnet-5-5'))).toBe(true)
  })

  test('the pinned model draws no warning', async ($, on) => {
    world(on, { model: 'claude-opus-5-5' })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ type: 'Text', text: /This session runs/ })).toBeUndefined()
  })

  // TST-0120 (project-os-cockpit FEAT-0187): a model chosen for the terminal
  // with ANTHROPIC_MODEL, and run by the session, is not a wrong model.
  test('a session on the model ANTHROPIC_MODEL chose draws no warning and adds none to the context', async ($, on) => {
    mock.env(on, { ANTHROPIC_MODEL: 'opus' })
    world(on, { model: 'claude-opus-5-5', settings: '{"model": "fable"}' })
    on('prompt.context', () => ({ blocks: [] }))
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ type: 'Text', text: /This session runs/ })).toBeUndefined()
    const ctx = await $.prompt.context({ blocks: [] } as any)
    expect(ctx.blocks.some(b => b.name === 'projectOsModel')).toBe(false)
  })

  test('the same session with ANTHROPIC_MODEL unset is warned, naming the model and the pin', async ($, on) => {
    world(on, { model: 'claude-opus-5-5', settings: '{"model": "fable"}' })
    on('prompt.context', () => ({ blocks: [] }))
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ type: 'Text', text: /This session runs claude-opus-5-5; this repo pins fable/ })).toBeDefined()
    const ctx = await $.prompt.context({ blocks: [] } as any)
    expect(ctx.blocks.some(b => b.name === 'projectOsModel' && b.text.includes('pins fable'))).toBe(true)
  })

  test('a session that left the model ANTHROPIC_MODEL chose is warned again', async ($, on) => {
    mock.env(on, { ANTHROPIC_MODEL: 'opus' })
    world(on, { model: 'claude-sonnet-5-5', settings: '{"model": "fable"}' })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ type: 'Text', text: /This session runs claude-sonnet-5-5; this repo pins fable/ })).toBeDefined()
  })

  test('a repo with no pin draws no warning', async ($, on) => {
    world(on, { model: 'claude-sonnet-5-5', settings: '{"hooks": {}}' })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ type: 'Text', text: /This session runs/ })).toBeUndefined()
  })
})

describe('the project line (TASK-0202)', () => {
  test('its facts come from the hint and the validator', () => {
    const facts = { ...parseHint(HINT_DOING), ...parseValidator({ exitCode: 1, stdout: VALIDATOR, stderr: '' }) }
    expect(lineText(facts)).toBe('FEAT-0157 doing · PHASE-046 · 2 validator errors · 1 review-stale · route: hand over long runs')
    expect(lineText(parseHint('project-os: no focus item resolved: nothing in flight. ...'))).toBe('no focus item')
    expect(parseValidator({ exitCode: 0, stdout: 'validate-docs: OK (x)\n', stderr: '' })).toEqual({ errors: 0, reviewStale: 0 })
  })

  test('a REVIEW-STALE printed as an error is counted once, as review-stale', () => {
    const out = 'ERROR [LINK] x\nERROR [REVIEW-STALE] ADR-1 is accepted\nvalidate-docs: FAIL (notes: FAIL)\n'
    expect(parseValidator({ exitCode: 1, stdout: out, stderr: '' })).toEqual({ errors: 1, reviewStale: 1 })
  })

  test('a REVIEW-STALE printed as a warning is not counted (TASK-0237)', () => {
    const out = 'WARN  [REVIEW-STALE] ADR-1 is accepted\nvalidate-docs: OK (notes: OK)\n'
    expect(parseValidator({ exitCode: 0, stdout: out, stderr: '' })).toEqual({ errors: 0, reviewStale: 0 })
  })

  test('a turn that changes the notes re-reads the line when it stops', async ($, on) => {
    const w = world(on, { prints: ['all-1\ndocs-1\n', 'all-2\ndocs-2\n'] })
    await $.turn.start({ text: 'set the focus', turnId: 't-1' })
    await sed($)
    const before = hintRuns(w)
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    await settle()
    expect(hintRuns(w)).toBe(before + 1)
  })

  test('notes changed between turns are re-read when the next turn starts', async ($, on) => {
    // Turn 1 starts and stops on docs-1; then another terminal changes the
    // notes; turn 2 starts on docs-2.
    const w = world(on, { prints: ['all-1\ndocs-1\n', 'all-1\ndocs-1\n', 'all-2\ndocs-2\n'] })
    await $.turn.start({ text: 'one', turnId: 't-1' })
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    await settle()
    const before = hintRuns(w)
    await $.turn.start({ text: 'two', turnId: 't-2' })
    await settle()
    expect(hintRuns(w)).toBe(before + 1)
  })

  test('a turn that starts on unchanged notes reads nothing again', async ($, on) => {
    const w = world(on, { prints: ['all-1\ndocs-1\n'] })
    await $.turn.start({ text: 'one', turnId: 't-1' })
    await $.classic.Stop({ session_id: 's-1', stop_hook_active: false })
    await settle()
    const before = hintRuns(w)
    await $.turn.start({ text: 'two', turnId: 't-2' })
    await settle()
    expect(hintRuns(w)).toBe(before)
  })

  test('a validator that did not finish leaves its counts out, never zero', () => {
    expect(parseValidator(undefined)).toBeUndefined()
    expect(parseValidator({ exitCode: 1, stdout: 'Traceback (most recent call last)\n', stderr: '' })).toBeUndefined()
    expect(lineText({ ...parseHint(HINT_DOING) })).toBe('FEAT-0157 doing · PHASE-046 · route: hand over long runs')
  })

  test('the line is drawn from the facts read at session start', async ($, on) => {
    world(on)
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const line = await ui.find({ key: 'project-os:line' })
    expect(line).toBeDefined()
    expect(line!.text).toContain('FEAT-0157 doing · PHASE-046 · 2 validator errors · 1 review-stale · route: hand over long runs')
  })

  test('a validator that times out leaves the count off the drawn line', async ($, on) => {
    world(on, { validator: undefined })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const line = await ui.find({ key: 'project-os:line' })
    expect(line!.text).not.toContain('validator')
  })

  // The test's own ui.render hook draws as another plugin would: Claude Code
  // 2.1.330 asks it for a row of its own (plugin "test"), not beneath this
  // plugin's row (TASK-0838). Here that row's hook sits beneath this plugin's;
  // in a session a plugin loaded first sits above it, so the line takes the
  // segment from the band's list of rows, which sees both orders.
  test("another plugin's segment beneath is joined to the end of the line", async ($, on) => {
    world(on, { band: false })
    on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
      const { Box, Text } = $.ui.resolve(e)
      return h(Box, { key: 'segment:test', flexDirection: 'row' }, h(Text, {}, ' · 3 need you'))
    })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const line = await ui.find({ key: 'project-os:line' })
    expect(line!.text).toMatch(/route: hand over long runs.* · 3 need you$/)
  })

  test("the other plugin's row is left out once its segment is on the line", async ($, on) => {
    world(on, { band: false })
    on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
      const { Box, Text } = $.ui.resolve(e)
      return h(Box, { key: 'segment:test', flexDirection: 'row' }, h(Text, {}, ' · 3 need you'))
    })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const drawn = await ui.drawn()
    expect(JSON.stringify(drawn).split('3 need you').length - 1).toBe(1)
    // No empty row is left where the other plugin's row was.
    const empty = (t: any): number => !t || typeof t !== 'object' ? 0
      : (t.type === 'Box' && !t.children?.length ? 1 : 0) + (t.children ?? []).reduce((n: number, c: any) => n + empty(c), 0)
    expect(empty(drawn)).toBe(0)
  })

  test('a segment that is no longer drawn leaves the line', async ($, on) => {
    world(on, { band: false })
    let shown = true
    on('ui.render', { component: 'AbovePrompt' }, ($, e, next) => {
      const { Box, Text } = $.ui.resolve(e)
      return shown ? h(Box, { key: 'segment:test', flexDirection: 'row' }, h(Text, {}, ' · 3 need you')) : next(e)
    })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect((await ui.find({ key: 'project-os:line' }))!.text).toContain('3 need you')
    shown = false
    await ui.redraw()
    expect((await ui.find({ key: 'project-os:line' }))!.text).not.toContain('3 need you')
  })

  test('a segment holding a Button stays in its own row, which Claude Code requires', async ($, on) => {
    world(on, { band: false })
    let pressed = 0
    on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
      const { Box, Button, Text } = $.ui.resolve(e)
      return h(Box, { key: 'segment:test', flexDirection: 'row' }, h(Text, {}, ' · 3 need you'),
        h(Button, { key: 'test-open', label: 'open', onPress: () => { pressed++ } }))
    })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const line = await ui.find({ key: 'project-os:line' })
    expect(line!.text).toMatch(/route: hand over long runs$/)
    await ui.press({ key: 'test-open', plugin: 'test' })
    expect(pressed).toBe(1)
  })

  test('only a segment of Boxes and Texts is moved', () => {
    expect(isPlain({ type: 'Box', props: { key: 'segment:x' }, children: [{ type: 'Text', children: [' · 3'] }] })).toBe(true)
    expect(isPlain({ type: 'Box', props: { key: 'segment:x' }, children: [{ type: 'Button', props: { key: 'x-open' } }] })).toBe(false)
    expect(isPlain({ type: 'engine', ref: 1 })).toBe(false)
  })

  test('a survey passes through untouched', async ($, on) => {
    world(on, { band: false })
    on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
      const { Text } = $.ui.resolve(e)
      return h(Text, {}, 'How was this session?')
    })
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND, props: { ...BAND.props, hasSurvey: true } })
    expect(await ui.find({ key: 'project-os:line' })).toBeUndefined()
    expect(await ui.find({ type: 'Text', text: 'How was this session?' })).toBeDefined()
  })

  test('the project facts are cut from the right in a narrow band', async ($, on) => {
    world(on)
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const facts = await ui.find({ type: 'Text', text: /FEAT-0157 doing/ })
    expect(facts!.props.wrap).toBe('truncate-end')
  })

  test('segments are taken out of the frozen tree beneath without changing it', () => {
    const seg = Object.freeze({ type: 'Box', props: { key: 'segment:x' }, children: [] })
    const engine = Object.freeze({ type: 'engine', ref: 1 })
    const tree = Object.freeze({ type: 'Box', props: {}, children: Object.freeze([engine, seg]) })
    const { segments, rest } = takeSegments(tree)
    expect(segments).toEqual([seg])
    expect((rest as any).children[0]).toBe(engine)
    expect((rest as any).children[1]).toEqual({ slot: true })
    expect(tree.children[1]).toBe(seg)
  })
})

describe('the tests and CI segment on the line (FEAT-0042, TASK-0215)', () => {
  test('the segment ends the project facts', () => {
    const facts = { ...parseHint(HINT_DOING), tests: 'tests 3/5 ✗1 ▶ TST-0004 2m' }
    expect(lineText(facts)).toBe('FEAT-0157 doing · PHASE-046 · route: hand over long runs · tests 3/5 ✗1 ▶ TST-0004 2m')
  })

  test('a segment script that failed, or printed nothing, is left out', () => {
    expect(parseSegment(undefined)).toBeUndefined()
    expect(parseSegment({ exitCode: 2, stdout: 'Traceback', stderr: '' })).toBeUndefined()
    expect(parseSegment({ exitCode: 0, stdout: '', stderr: '' })).toBeUndefined()
    expect(parseSegment({ exitCode: 0, stdout: 'CI ✗ android-tests 8bf1562\n', stderr: '' })).toBe('CI ✗ android-tests 8bf1562')
  })

  test('session start draws the segment, after refreshing CI in the background', async ($, on) => {
    const w = world(on, { segments: ['CI ✗ android-tests 8bf1562'] })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    const line = await ui.find({ key: 'project-os:line' })
    expect(line!.text).toContain('route: hand over long runs · CI ✗ android-tests 8bf1562')
    const ci = w.runs.find(r => r[1] === 'tools/scripts/ci-status.py')
    expect(ci).toEqual(['python3', 'tools/scripts/ci-status.py', '--repo-root', ROOT, '--max-age', '300', '--quiet'])
  })

  // Both wait out the real interval, three seconds, because the module the
  // harness loads is not the copy this file imports.
  test('during a long tool call the segment is re-read, so a push shows its tests filling in', async ($, on) => {
    const w = world(on, { segments: ['', '', 'tests 2/3 ▶ TST-0003 0s'], toolMs: 3300 })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const before = segmentRuns(w)
    await $.tool.call({ tool: 'Bash', input: { command: 'git push' } } as any)
    expect(segmentRuns(w)).toBe(before + 1)
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect((await ui.find({ key: 'project-os:line' }))!.text).toContain('tests 2/3 ▶ TST-0003')
  })

  test('with no tool running and no test run in progress, nothing is re-read', async ($, on) => {
    const w = world(on, { segments: ['CI ✗ android-tests 8bf1562'] })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const before = segmentRuns(w)
    await new Promise(r => setTimeout(r, 3300))
    expect(segmentRuns(w)).toBe(before)
  })
})

describe('a terminal that turns the line off (project-os-dev TASK-0220)', () => {
  test('no line is drawn, and a segment beneath is left as it was', async ($, on) => {
    mock.env(on, { PROJECT_OS_NO_LINE: '1' })
    world(on, { band: false })
    on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
      const { Box, Text } = $.ui.resolve(e)
      return h(Box, { key: 'segment:test', flexDirection: 'row' }, h(Text, {}, ' · 3 need you'))
    })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ key: 'project-os:line' })).toBeUndefined()
    expect(await ui.find({ type: 'Text', text: /FEAT-0157/ })).toBeUndefined()
    expect((await ui.find({ key: 'segment:test' }))!.text).toBe(' · 3 need you')
  })

  test('the wrong-model warning is still drawn and still told to the model', async ($, on) => {
    mock.env(on, { PROJECT_OS_NO_LINE: '1' })
    world(on, { model: 'claude-sonnet-5-5' })
    on('prompt.context', () => ({ blocks: [] }))
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ key: 'project-os:line' })).toBeUndefined()
    expect(await ui.find({ type: 'Text', text: /This session runs claude-sonnet-5-5/ })).toBeDefined()
    const ctx = await $.prompt.context({ blocks: [] } as any)
    expect(ctx.blocks.some(b => b.name === 'projectOsModel')).toBe(true)
  })

  test('CI is still fetched, and nothing else the line needs is run', async ($, on) => {
    mock.env(on, { PROJECT_OS_NO_LINE: '1' })
    const w = world(on, { toolMs: 50 })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await sed($)
    await settle()
    expect(w.runs.some(r => r[1] === 'tools/scripts/ci-status.py')).toBe(true)
    expect(hintRuns(w)).toBe(0)
    expect(segmentRuns(w)).toBe(0)
    expect(w.runs.some(r => r[1] === 'tools/scripts/validate-docs.sh')).toBe(false)
  })

  test('the close-out marker is still left', async ($, on) => {
    mock.env(on, { PROJECT_OS_NO_LINE: '1' })
    const w = world(on, { prints: ['all-1\ndocs-1\n', 'all-1\ndocs-1\n', 'all-2\ndocs-1\n'] })
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    await $.turn.start({ turnId: 't1', text: 'go' } as any)
    await sed($)
    await $.classic.Stop({ session_id: 's-1' } as any)
    expect(markers(w)).toHaveLength(1)
  })

  test('an empty value leaves the line on', async ($, on) => {
    mock.env(on, { PROJECT_OS_NO_LINE: '' })
    world(on)
    await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
    await settle()
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect((await ui.find({ key: 'project-os:line' }))!.text).toContain('FEAT-0157 doing')
  })
})

const finishes = (w: World) => w.runs.filter(r => r[1] === 'tools/scripts/estimate.py' && r[2] === '--finish')
const estimateReads = (w: World) => w.runs.filter(r => r[1] === 'tools/scripts/estimate.py' && r[2] === '--segment')
const FINISH = ['python3', 'tools/scripts/estimate.py', '--finish', '--model', 'claude-opus-5-5', '--session', 's-1', '--repo-root', ROOT]
const task = (status: string) => ({ id: `t-${status}`, type: 'subagent', status, description: 'x' })
const stop = ($: any, extra: Record<string, unknown> = {}) =>
  $.classic.Stop({ session_id: 's-1', stop_hook_active: false, ...extra })
const start = async ($: any) => {
  await $.session.start({ cwd: ROOT, surface: null, isInteractive: true } as any)
  await settle()
}
const lineNow = async ($: any) => {
  const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
  return (await ui.find({ key: 'project-os:line' }))!.text as string
}

describe('when you are needed again (project-os-dev TASK-0240)', () => {
  test('the line starts with what estimate.py prints, read for this session', async ($, on) => {
    const w = world(on, { estimates: ['back ~14:40'] })
    await start($)
    expect(await lineNow($)).toContain('back ~14:40 · FEAT-0157 doing')
    expect(estimateReads(w)[0]).toEqual(['python3', 'tools/scripts/estimate.py', '--segment', '--session', 's-1', '--repo-root', ROOT])
  })

  test('nothing shows when it prints nothing', async ($, on) => {
    world(on)
    await start($)
    expect(await lineNow($)).toContain('FEAT-0157 doing')
    expect(await lineNow($)).not.toContain('back')
  })

  test('an estimate saved by a tool call is drawn when the call ends', async ($, on) => {
    world(on, { estimates: ['', 'back ~14:40'] })
    await start($)
    await sed($)
    await settle()
    expect(await lineNow($)).toContain('back ~14:40')
  })

  test('with no tool running, a time still to come is re-read as the clock moves', async ($, on) => {
    world(on, { estimates: ['back ~14:40', 'any moment, by 15:10'] })
    await start($)
    await new Promise(r => setTimeout(r, 3300))
    expect(await lineNow($)).toContain('any moment, by 15:10')
  })

  test("'any moment' is re-read, so it turns into the minutes over", async ($, on) => {
    world(on, { estimates: ['any moment, by 15:10', '1 min over, was 14:40'] })
    await start($)
    await new Promise(r => setTimeout(r, 3300))
    expect(await lineNow($)).toContain('1 min over, was 14:40')
  })

  test('the minutes over are re-read, so they keep counting', async ($, on) => {
    world(on, { estimates: ['1 h 59 min over, was 14:40', 'overdue, was Tue 14:40'] })
    await start($)
    await new Promise(r => setTimeout(r, 3300))
    expect(await lineNow($)).toContain('overdue, was Tue 14:40')
  })

  // A test of its own: two intervals would run past the five-second limit.
  test("'overdue' is not re-read, so the reading stops", async ($, on) => {
    const w = world(on, { estimates: ['overdue, was Tue 14:40'] })
    await start($)
    const before = estimateReads(w).length
    await new Promise(r => setTimeout(r, 3300))
    expect(estimateReads(w)).toHaveLength(before)
  })

  test('a normal stop finishes the estimate, within a time limit, and the time leaves the line', async ($, on) => {
    const w = world(on, { estimates: ['back ~14:40'] })
    await start($)
    await stop($, { background_tasks: [] })
    await settle()
    expect(finishes(w)).toEqual([FINISH])
    expect(w.estimateLimits.every(t => t === 10_000)).toBe(true)
    expect(await lineNow($)).not.toContain('back ~14:40')
  })

  test('a Stop input with no background_tasks has nothing running', async ($, on) => {
    const w = world(on)
    await stop($)
    expect(finishes(w)).toEqual([FINISH])
  })

  test('not finished while a background task runs, is pending or has an unknown status', async ($, on) => {
    const w = world(on, { estimates: ['back ~14:40'] })
    await start($)
    for (const status of ['running', 'pending', 'something-new']) {
      await stop($, { background_tasks: [task('completed'), task(status)] })
    }
    await settle()
    expect(finishes(w)).toHaveLength(0)
    expect(await lineNow($)).toContain('back ~14:40')
  })

  test('finished when the listed tasks have all ended', async ($, on) => {
    const w = world(on)
    await stop($, { background_tasks: ['completed', 'failed', 'killed', 'stopped', 'cancelled'].map(task) })
    expect(finishes(w)).toEqual([FINISH])
  })

  test('not finished for a stop another hook blocked', async ($, on) => {
    const w = world(on, { stop: { block: 'the change note is missing' } })
    await stop($)
    expect(finishes(w)).toHaveLength(0)
  })

  test('not finished when a hook hands the model more to act on', async ($, on) => {
    const w = world(on, { stop: { additionalContext: ['one more thing'] } })
    await stop($)
    expect(finishes(w)).toHaveLength(0)
  })

  test('the two rules, on their own', () => {
    expect(keptGoing(undefined)).toBe(false)
    expect(keptGoing({})).toBe(false)
    expect(keptGoing({ block: 'x', preventContinuation: true })).toBe(false)
    expect(stillRunning(undefined)).toBe(false)
    expect(stillRunning([])).toBe(false)
  })

  test('a finish that fails leaves the stop as it was', async ($, on) => {
    const w = world(on, { finishFails: true })
    const r = await stop($)
    expect(finishes(w)).toHaveLength(1)
    expect((r as any).block).toBeUndefined()
  })

  test('a stop with no session root ends with what the other hooks answered', async ($, on) => {
    const w = world(on, { stop: { stopReason: 'kept' }, rootFails: true })
    expect((await stop($) as any).stopReason).toBe('kept')
    expect(finishes(w)).toHaveLength(0)
  })

  test('with PROJECT_OS_NO_LINE set, nothing is read or drawn and the estimate is still finished', async ($, on) => {
    mock.env(on, { PROJECT_OS_NO_LINE: '1' })
    const w = world(on, { estimates: ['back ~14:40'] })
    await start($)
    await sed($)
    await stop($)
    await settle()
    expect(estimateReads(w)).toHaveLength(0)
    const ui = await $.ui.mount({ plugin: 'project-os', surface: 'terminal', ...BAND })
    expect(await ui.find({ type: 'Text', text: /back ~/ })).toBeUndefined()
    expect(finishes(w)).toEqual([FINISH])
  })
})

const aborted = ($: any, extra: Record<string, unknown> = {}) =>
  $.turn.complete({ turnId: 't-1', isAborted: true, answer: '', reason: 'aborted', ...extra } as any)
const completed = ($: any, extra: Record<string, unknown> = {}) =>
  aborted($, { isAborted: false, reason: 'completed', ...extra })
const state = async ($: any, w: World, at: number, waitingFor?: string) => {
  w.now = at
  await $.session.state(waitingFor ? { status: 'waiting', waitingFor } : { status: 'busy' })
  await settle()
}
const turn = ($: any) => $.turn.start({ text: 'go', turnId: 't-1' })
const watches = (w: World) => w.runs.filter(r => r[1] === 'tools/scripts/estimate.py' && r[2] === '--watch')
/** The waits of the last write, or '' when it had none. */
const waitsNow = (w: World) => {
  const last = watches(w).at(-1)!
  return last.includes('--waits') ? last[last.indexOf('--waits') + 1]! : ''
}
const STOPPED = ['python3', 'tools/scripts/estimate.py', '--finish', '--stopped', '--model', 'claude-opus-5-5', '--session', 's-1', '--repo-root', ROOT]

describe("what the estimate's history needs (project-os-dev TASK-0244)", () => {
  test('the first state heard is written at once, so a job with no wait counts as watched', async ($, on) => {
    const w = world(on)
    await state($, w, 1000)
    expect(watches(w)).toEqual([['python3', 'tools/scripts/estimate.py', '--watch', '1000', '--model', 'claude-opus-5-5', '--session', 's-1', '--repo-root', ROOT]])
    expect(w.estimateLimits).toEqual([10_000])
    await state($, w, 1005)
    expect(watches(w)).toHaveLength(1)
  })

  test("every prompt that stops the main turn is timed, each from its first 'waiting' to the next other state", async ($, on) => {
    const w = world(on)
    await turn($)
    await state($, w, 1000)
    let at = 1010
    const want: string[] = []
    for (const kind of ['permission prompt', 'input needed', 'sandbox request', 'goal proposal', 'worker request']) {
      await state($, w, at, kind)
      await state($, w, at + 20, kind)
      await state($, w, at + 60)
      want.push(`${at}-${at + 60}`)
      expect(waitsNow(w)).toBe(want.join(','))
      at += 100
    }
    expect(watches(w).at(-1)).toContain('1000')
  })

  test('a dialog the person opened, and a prompt with no main turn running, are not waits', async ($, on) => {
    const w = world(on)
    await turn($)
    await state($, w, 1000)
    await state($, w, 1010, 'dialog open')
    await state($, w, 1070)
    await completed($)
    await state($, w, 1100, 'permission prompt')
    await state($, w, 1160)
    expect(watches(w)).toHaveLength(1)
  })

  test("a sub-agent's turn ending does not stop the timing", async ($, on) => {
    const w = world(on)
    await turn($)
    await state($, w, 1000)
    await aborted($, { agentId: 'agent-1' })
    await state($, w, 1010, 'permission prompt')
    await state($, w, 1070)
    expect(waitsNow(w)).toBe('1010-1070')
    expect(finishes(w)).toHaveLength(0)
  })

  test('a wait still open when the turn ends is closed there', async ($, on) => {
    const w = world(on)
    await turn($)
    await state($, w, 1000, 'input needed')
    w.now = 1030
    await completed($)
    await settle()
    expect(waitsNow(w)).toBe('1000-1030')
  })

  test('a turn stopped with Esc closes the estimate, marked, and the time leaves the line', async ($, on) => {
    const w = world(on, { estimates: ['back ~14:40'] })
    await start($)
    await turn($)
    const r = await aborted($)
    await settle()
    expect(finishes(w)).toEqual([STOPPED])
    expect((r as any).text).toBe('ended')
    expect(w.estimateLimits.every(t => t === 10_000)).toBe(true)
    expect(await lineNow($)).not.toContain('back ~14:40')
  })

  test('a turn that ends by itself is not finished here: the Stop does that', async ($, on) => {
    const w = world(on)
    await turn($)
    await completed($)
    expect(finishes(w)).toHaveLength(0)
  })

  test('the waits are written before the history line is made from them', async ($, on) => {
    const w = world(on, { watchMs: 200 })
    await turn($)
    await $.session.state({ status: 'busy' })
    await aborted($)
    expect(w.written).toEqual(['watch', 'finish'])
  })

  test('a finish that fails leaves the stopped turn as it was', async ($, on) => {
    const w = world(on, { finishFails: true })
    expect((await aborted($) as any).text).toBe('ended')
    expect(finishes(w)).toHaveLength(1)
  })

  test('a failure before the finish leaves the stopped turn as it was', async ($, on) => {
    const w = world(on, { rootFails: true })
    expect((await aborted($) as any).text).toBe('ended')
    expect(finishes(w)).toHaveLength(0)
  })

  test('with no model to read, none is passed, and the waits are still written', async ($, on) => {
    const w = world(on, { modelFails: true })
    await state($, w, 1000)
    await stop($)
    expect(watches(w)).toHaveLength(1)
    expect(watches(w)[0]).not.toContain('--model')
    expect(finishes(w)).toHaveLength(1)
    expect(finishes(w)[0]).not.toContain('--model')
  })

  test('with PROJECT_OS_NO_LINE set, the waits are still timed and a stopped turn still closes', async ($, on) => {
    mock.env(on, { PROJECT_OS_NO_LINE: '1' })
    const w = world(on)
    await turn($)
    await state($, w, 1000, 'permission prompt')
    await state($, w, 1060)
    await aborted($)
    expect(waitsNow(w)).toBe('1000-1060')
    expect(finishes(w)).toEqual([STOPPED])
  })
})
