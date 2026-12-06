# One question, from the chat to a cited answer

This is a single chat question. The terminal skips the chat and the HTTP call and asks the query engine directly. Building the index already happened, so it is not on this path.

![Swimlane of one chat question. The person asks, the chat posts to the API, the API checks the question, retrieval keeps the 10 nearest chunks then the best 3, Gemini writes from those passages, and the API returns the answer, source, and confidence for the chat to show.](architecture/request.svg)

llama-rag-demo · chat · POST /ask · cosine · rerank · Gemini
