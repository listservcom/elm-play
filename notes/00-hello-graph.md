# Stage 0: hello graph

**Question.** When a model can only answer with node ids and edges, what does it do?

**Smallest change.** A text file goes straight to extract. The graph is ids only:
nodes have an id, edges have an id, a source (s) and a target (t).

**Try.**

    play run examples/bike.txt
    play run examples/bike.txt --addon only-these-keys
    play run examples/bike.txt --reasoning high
    play run examples/bike.txt --model claude-sonnet-5-5

**Watch for.** The "extras" line: keys the model added that our shape doesn't have.
Without the add-on, those show what it wanted to say. With it, the graph is just
dots and lines: can you tell what any node is?

**Saw.** (fill in)

**Keep or undo.** (fill in)
