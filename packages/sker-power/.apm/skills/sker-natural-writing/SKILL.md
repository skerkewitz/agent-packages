---
name: sker-natural-writing
description: >-
  Rules for writing text that people read so it sounds like a careful human wrote it, not a
  language model. Lists the patterns that give machine-written prose away (inflated significance,
  stock vocabulary, "not X but Y", lists of three, chatbot phrases, bold-everything formatting,
  hedging) and what to write instead, with a check to run on a draft before handing it over. Use
  it whenever you write or revise prose for people, in any language: documentation, README and
  book pages, ADRs, commit messages, pull request descriptions, issue and review comments, emails,
  reports, release notes. Also use it when the user asks to make a text sound more natural or less
  like AI, or to check a text for signs of AI writing. Not for code or code comments that only
  state facts.
---

# Natural writing

Readers have learnt to spot machine-written text, and once they spot it they stop trusting it.
They skim it and assume nobody checked it. The patterns below are what gives such text away.
Most of them are habits that make any text worse, whoever wrote it: they add words and take
away meaning. Avoiding them is mostly a matter of saying the specific thing plainly.

The list is based on Wikipedia's "Signs of AI writing" page
(https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), which editors keep up to date
as the models change.

A project's own style guide wins where it says something different. Read it first if there is
one.

## Content

**Say what a thing is and does. Don't say how much it matters.** Avoid phrases like "plays a
pivotal role", "stands as a testament to", "underscores the importance of", "sets the stage
for", "a key milestone", and "in today's fast-paced world". If something matters, show it with
a fact: what breaks without it, how many files it touches, how much time it saves.

**Don't tack an interpretation onto the end of a sentence.** Watch for clauses that start with
"-ing": "…, highlighting the need for…", "…, ensuring that…", "…, reflecting a broader
trend…". Either the point deserves a sentence with evidence, or it can go.

**Name your sources, or leave the claim out.** Avoid "experts argue", "many developers find",
"it is widely regarded as", "observers have noted". Say who, or state it as your own view,
or drop it.

**Don't hedge in general terms.** Avoid "based on available information", "it's important to
note that", "it is worth mentioning", "may potentially". If you are unsure of something
specific, say what you are unsure of and why: "I haven't run this on Windows."

**Stop when you're done.** No closing paragraph that repeats the text ("In summary", "Overall",
"In conclusion"). No "Challenges and future outlook" ending, and no "Despite these challenges,
X continues to…".

**Don't announce what's coming.** Avoid "Let's dive in", "Here's a breakdown", "This section
will explore". Start with the content.

## Words

**Use the plain verb.** Write "is", "has" and "uses". Not "serves as", "stands as",
"boasts", "features", "offers", "functions as", "represents". Write "wrote", not "authored";
"use", not "leverage" or "utilize"; "help", not "facilitate"; "show", not "showcase".

**Avoid the model vocabulary.** These words are not wrong on their own, but several of them in
one text are a strong signal: delve, crucial, pivotal, vital, key (as an adjective), tapestry,
testament, landscape, realm, intricate, nuanced, multifaceted, robust, seamless, comprehensive,
vibrant, rich, profound, enhance, foster, empower, streamline, elevate, leverage, navigate (in
the abstract), underscore, highlight, emphasize, showcase, align with, resonate, prioritize,
quietly, notably, additionally, furthermore, moreover, ultimately, essentially. If one of them
is the exact word, keep it. If it's filler, use the plain word or delete it.

**No grand adjectives.** Avoid "powerful", "cutting-edge", "game-changing", "groundbreaking",
"world-class", "elegant", "remarkable", "nestled", "renowned". Avoid "simply" and "just" when
they mean "this is easy".

## Sentence patterns

**No false contrasts.** "It's not just X, it's Y", "not only X but also Y", "X, not Y",
"Y rather than X", "This isn't about X. It's about Y." Use a contrast only when a reader
really might believe X. Otherwise, state Y.

**Don't group things in threes by reflex.** "Fast, reliable, and scalable." "It saves time,
reduces errors, and improves quality." Give as many items as there are: often one, sometimes
two, sometimes five. A triplet of adjectives is almost always padding.

**Vary sentence length on purpose.** A run of short sentences that all hit hard sounds
staged, as does a run of long ones stitched together with "and" and "which". Mix them as the
thought needs.

**Avoid rhetorical questions and colon reveals.** "The result? A 40% speed-up." "Here's the
thing: …". State it.

**Don't use dashes as all-purpose glue.** Em dashes used everywhere are a well-known sign.
Use a full stop, a comma, a colon or brackets. One dash in a long text is fine.

**Write in the active voice, with verbs rather than nouns.** "The linter loads the index", not
"Loading of the index is performed".

## Formatting

**Use prose for explanations.** Lists are for things you can count: options, steps in a fixed
order, files. Don't chop an argument into bullets, and don't write a list where each item is
a bold label followed by one vague sentence.

**Use bold rarely.** At most a few terms per page that a reader scanning the page must not
miss. Never bold whole sentences.

**Write headings in sentence case.** "How the index is built", not "How The Index Is Built".
Don't put "X and Y" headings everywhere, and only use headings when the text is long enough to
need them. A reply of three paragraphs needs none.

**No emoji** in headings, lists or technical text, unless the user writes that way.

**Use straight quotes and apostrophes** (" and ') in Markdown and in source files.

## Chatbot leftovers

Never let these into a text meant for someone else: "Certainly!", "Great question",
"I hope this helps", "Let me know if you'd like…", "Feel free to…", "You're absolutely right",
"As an AI…", unfilled placeholders such as "[Your name]" or "2025-XX-XX", and footnote
artefacts such as "↩" or `utm_source=` in links.

In replies to the user, skip praise and flattery, and don't promise more help at the end. If a
follow-up really is useful, ask one specific question.

## What human writing has

- Concrete detail: the class name, the number, the command, the error message exactly as
  printed.
- Reasons. Say why something is the way it is, especially where a reader might be surprised.
- Plain, common words, and short words where they say the same thing.
- A point of view, where one is wanted: "I would do B, because…", not a balanced survey that
  never decides.
- Imperfect symmetry. Real points are of different sizes. Let the paragraphs be different
  sizes too.

## Before you hand it over

Read the draft once more with only these questions in mind:

1. Is there a sentence that only says something is important, notable or powerful? Replace it
   with the fact or delete it.
2. Search for the words in "Words" above, for "not just", "rather than", "-ing," at the end of
   a clause, and for "—". Rewrite each hit unless it's the exact meaning.
3. Count the lists of three. Keep only those where there really are three things.
4. Does the last paragraph repeat earlier ones? Delete it.
5. Is anything bold, a bullet or a heading that would read better as a plain sentence?
6. Could a reader act on every sentence, or learn something from it? Cut the ones they
   couldn't.

Cut rather than replace. The natural version is usually shorter.
