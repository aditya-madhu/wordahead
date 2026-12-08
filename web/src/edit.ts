export function position(text: string, start: number, end: number) {
  if (start !== end) return null;
  const left = text.slice(0, start);
  const prefix = left.match(/[A-Za-z]+(?:['’][A-Za-z]+)*['’]?$/)?.[0] || "";
  if (!prefix && left && !/\s$/.test(left)) return null;
  if (prefix.length > 64) return null;
  const anchor = start - prefix.length;
  const span =
    text.slice(anchor).match(/^[A-Za-z]+(?:['’][A-Za-z]+)*['’]?/)?.[0] || "";
  return {
    context: text.slice(Math.max(0, anchor - 512), anchor),
    prefix,
    anchor,
    end: anchor + span.length,
  };
}
export function applyWord(text: string, caret: number, word: string) {
  const p = position(text, caret, caret);
  if (
    !p ||
    !/^[a-z]+(?:'[a-z]+)*$/i.test(word) ||
    !word.toLowerCase().startsWith(p.prefix.toLowerCase().replaceAll("’", "'"))
  )
    return null;
  const insertion = p.prefix + word.slice(p.prefix.length);
  const existing = text.slice(p.anchor, p.end);
  return {
    text: text.slice(0, p.anchor) + insertion + text.slice(p.end),
    caret: p.anchor + insertion.length,
    saved: Math.max(0, insertion.length - existing.length - 1),
  };
}

export function recentWords(left: string) {
  const seen = new Map<string, string>();
  for (const match of left
    .replaceAll("’", "'")
    .matchAll(/[A-Za-z]+(?:'[A-Za-z]+)*/g)) {
    const word = match[0];
    if (word.length > 64) continue;
    seen.delete(word.toLowerCase());
    seen.set(word.toLowerCase(), word);
  }
  return [...seen.values()].reverse().slice(0, 48);
}
