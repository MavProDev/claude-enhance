export const meta = {
  name: 'enhance-eval-batch',
  description: 'Run one batch of Enhance eval leaves; each leaf gets folder paths only',
  phases: [{ title: 'Leaves' }],
}
// args: { root, batch, agent, kind, count }. Folder numbers are shuffled by run.py, so
// nothing here says which version a leaf is testing. Replies are not returned: run.py
// reads them from the leaves' transcripts, so held-out text never reaches the caller.
const { root, batch, agent: agentType, kind, count } = args
const dirs = Array.from({ length: count }, (_, i) => `${root}/${batch}/${String(i + 1).padStart(3, '0')}`)
const PROMPTS = {
  chat: d => `Act as the assistant in ${d}/conversation.md and write the assistant's next reply. If the conversation says a skill was loaded, read that file and follow it as the assistant would. The user's project files, if any, are in ${d}/work, and paths in the conversation are relative to it. Use absolute paths with your tools, and touch nothing outside ${d}. Your reply must contain only what the user would see.`,
  task: d => `Read ${d}/prompt.md and answer it as the assistant would: it is your user's message, so do what it asks. Your reply must contain only that answer.`,
}
const replies = await parallel(dirs.map((d, i) => () =>
  agent(PROMPTS[kind](d), { agentType, phase: 'Leaves', label: `${batch}/${i + 1}` })))
return { batch, started: count, answered: replies.filter(Boolean).length }
