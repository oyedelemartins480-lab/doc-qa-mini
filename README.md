<p align="center"><img src="assets/banner.svg" alt="doc-qa-mini" width="100%"></p>

[![CI](https://github.com/oyedelemartins480-lab/doc-qa-mini/actions/workflows/ci.yml/badge.svg)](https://github.com/oyedelemartins480-lab/doc-qa-mini/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/Python%203.10%2B-f472b6?style=flat&labelColor=0e131b) ![zero dependencies](https://img.shields.io/badge/zero%20dependencies-f472b6?style=flat&labelColor=0e131b) ![optional LLM](https://img.shields.io/badge/optional%20LLM-f472b6?style=flat&labelColor=0e131b) [![MIT](https://img.shields.io/badge/licence-MIT-8b98a9?style=flat)](LICENSE)

Ask a chatbot about your school handbook and it will answer confidently, whether or not it has read it. This finds the sentence, quotes it, and gives you the line number.

```console
$ docqa examples/library-handbook.md -q "How much is the fine for late books?"
Late books cost ₦50 per day for each book.

  [1] examples/library-handbook.md:21  Late returns and lost books
  [2] examples/library-handbook.md:13  Borrowing
  [3] examples/library-handbook.md:33  Group study rooms

$ docqa examples/library-handbook.md -q "What happens if I lose a book?"
If you lose a book, pay the cost of a replacement plus a ₦1,000 processing fee.

  [1] examples/library-handbook.md:21  Late returns and lost books
  [2] examples/library-handbook.md:13  Borrowing
  [3] examples/library-handbook.md:33  Group study rooms

$ docqa examples/library-handbook.md -q "Who is the vice chancellor?"
Not in the documents, as far as I can find.
```

That last answer matters as much as the first two.

## Install

```bash
pip install git+https://github.com/oyedelemartins480-lab/doc-qa-mini
```

```bash
docqa notes/ -q "..."        # a folder of .md and .txt files
docqa notes/                 # type several questions
```

Everything runs on your computer. No key, no model, no internet.

## Add a language model if you want sentences written for you

Any service with an OpenAI-style API works, including a local one:

```bash
export LLM_BASE_URL=http://localhost:11434/v1     # Ollama, for example
export LLM_MODEL=your-model-name
docqa notes/ --llm -q "..."
```

The model only sees the passages that were found, has to cite them as `[1]`, and is told to say when the answer isn't there. If it cites a passage that doesn't exist, you get a warning. This is **retrieval-augmented generation** (RAG) with nothing hidden: find first, then write.

With a hosted service, those passages are sent to it. Don't use one for documents you wouldn't email to a stranger.

## How the finding works

1. **Cut** the documents into short passages, never across a heading.
2. **Score** each with BM25, the formula search engines relied on for decades. Rare words count for more, repeats count less each time, and long passages get no free advantage.
3. **Choose** the best sentence in the best passage.
4. **Check** that enough of the question's important words were found. If not, say so.

It's all in [`index.py`](docqa/index.py), about 80 lines.

## Why not embeddings?

Embeddings match meaning, so "automobile" finds "car". They also need a model, a place to keep vectors, and they can be confidently wrong in ways that are hard to see. Matching words is fast, free and explainable, and a good first version of any RAG system. Add embeddings when you can show the words are the problem.

**So its main limit:** ask about "opening times" when the document says "hours" and it may miss. Use the document's own words. It reads Markdown and plain text only; convert PDFs first.

## Licence

MIT. See [LICENSE](LICENSE).

---

Built by [Martins Oyedele](https://wmars.live) in Lagos, Nigeria.
