# Three-minute interview walkthrough

1. Launch the server from the README and open **Editor**. Select **Alice in Wonderland**. On the shipped Gutenberg baseline the top result for “Alice was beginning to get very ” is “tired”. Press Tab, then type punctuation. Point out the caret position and estimated keystrokes saved.
2. Enter “Down the rabbit hoXX, again”. Put the caret immediately after “ho”. Click “hole”. The editor replaces the active word, retains the comma and the rest of the line, and leaves the caret after “hole”.
3. Select **A short email**. Compare its suggestions with the literary example. The vocabulary came from one nineteenth-century novel. Select **Transformer reranker** after caching its weights. It can reorder corpus words and eligible terms encountered earlier in this draft.
4. Open **Benchmark**. Compare next-word Top-3 with prefix Top-3, then compare the two savings totals and warm p95 latency. Explain the cold-load cost separately. Read one missed prediction aloud and check whether the target was outside the training vocabulary.
5. Switch back to **Editor**, turn suggestions off and press Tab to demonstrate ordinary focus navigation. Explain that the measured savings assume the typist accepts every exact, profitable top suggestion.
