from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_BREAK
from pathlib import Path

OUT = Path(r"C:\Users\prakash shaw\OneDrive\Desktop\Projects\AI Quiz Engine\AI_Quiz_Engine_Mock_Interview_Handbook.docx")

sections = [
    ("Architecture and Request Lifecycle", [
        ("Walk me through the complete lifecycle of a new quiz generation request.",
         "End-to-end system ownership, service boundaries, and the ability to explain a distributed workflow precisely.",
         "Situation", "Quiz generation has variable latency because it depends on Gemini, while the browser still needs an immediate and traceable response.",
         "Task", "I needed one job identity that could move through the React client, Express API, Kafka, Python worker, Gemini, and MongoDB without holding the original HTTP connection open.",
         "Action", "QuizGenerator.jsx sends POST /api/quizzes with topic and an optional question count. index.js normalizes the topic, checks Redis, falls back to MongoDB, creates an ObjectId, and inserts a quizzes document with status pending. It publishes quiz_id, topic, and num_questions to generation_requests through kafka.js. worker.py consumes that JSON, calls gemini-2.5-flash with JSON response mode, parses the response, and updates the same document to completed with its result. QuizLibrary.jsx later observes that state through HTTP polling.",
         "Result", "The API acknowledges work quickly, the generation tier runs independently, and MongoDB becomes the shared source of truth for the job lifecycle.",
         ["Why is the MongoDB record created before the Kafka event?", "What happens if database insertion succeeds but publication fails?", "Where would you add a correlation ID?"]),
        ("Where is the asynchronous boundary in your system, and what is still synchronous?",
         "Correct use of asynchronous terminology rather than equating async with language syntax.",
         "Situation", "The project contains asynchronous service-to-service processing, but not every operation is nonblocking.",
         "Task", "I needed to separate user-facing request latency from AI processing latency.",
         "Action", "The Express POST finishes after persistence and Kafka publication; it does not wait for Gemini. The Python worker then processes the event independently. Inside that worker, generate_content is a blocking call and each worker process handles one consumed record at a time. React is also decoupled from the original POST and later reads status through polling.",
         "Result", "The system is asynchronous at the architectural level even though the Gemini SDK call within one worker is synchronous. Additional workers and Kafka partitions provide parallelism.",
         ["Would converting the Python call to async automatically improve throughput?", "What limits useful worker concurrency?", "How would backpressure appear?"]),
        ("Why did you model quiz generation as a state machine in MongoDB?",
         "Job-state modeling and durable coordination.",
         "Situation", "The API, worker, and browser operate at different times and cannot rely on an in-memory request object.",
         "Task", "They needed a durable status that survives process restarts and client disconnections.",
         "Action", "index.js inserts pending before dispatch. worker.py changes the same record to completed and attaches result. GET /api/quizzes/:id returns status and result, while the library reads the collection and renders controls according to status.",
         "Result", "MongoDB coordinates the workflow without direct coupling between the browser and worker. The next improvement is to add explicit queued, processing, failed, and retrying states with timestamps and allowed transitions.",
         ["How would you prevent an invalid transition from completed back to processing?", "Which timestamps would you record?", "How would you identify stuck jobs?"]),
        ("Why does the worker expose a small HTTP server even though it is a Kafka consumer?",
         "Deployment awareness and operational health checks.",
         "Situation", "Some web-oriented hosting platforms expect a process to bind to the assigned PORT and answer health checks.",
         "Task", "The Kafka worker had to remain recognized as healthy while its real work happened in the consumer loop.",
         "Action", "worker.py starts HTTPServer on a daemon thread and returns HTTP 200 for GET requests, then runs the Kafka poll loop on the main thread.",
         "Result", "The hosting platform can keep the service alive. For production, I would make readiness reflect Kafka, MongoDB, and worker-loop health instead of always returning 200.",
         ["What is the difference between liveness and readiness?", "Can the current endpoint report healthy when Kafka is broken?", "How would you expose consumer lag?"]),
    ]),
    ("Technology Selection and Alternatives", [
        ("Why did you choose Kafka instead of calling Gemini synchronously from Express?",
         "Latency isolation, burst handling, and understanding the cost of distributed systems.",
         "Situation", "Gemini latency and availability are external to my API, and a long-held HTTP request is vulnerable to proxy and platform timeouts.",
         "Task", "I wanted the API to accept work quickly and let AI processing continue even if the client navigated away.",
         "Action", "The API persists a pending record and sends a compact command to Kafka. A separate Python consumer owns the expensive generation step and writes completion back to MongoDB.",
         "Result", "API responsiveness no longer equals model latency, and Kafka can absorb a burst. Kafka does not make one Gemini call faster; it trades simpler synchronous code for buffering, independent scaling, and recoverability.",
         ["When would synchronous processing be the better design?", "What operational complexity did Kafka add?", "How would you give the user an estimated wait time?"]),
        ("Why Kafka rather than RabbitMQ for a task-oriented workflow?",
         "Ability to compare broker semantics without claiming one product is universally superior.",
         "Situation", "Quiz generation resembles a work queue, for which RabbitMQ is a strong conventional choice.",
         "Task", "I selected a broker that could support worker scaling now and retained events or additional consumers later.",
         "Action", "Kafka stores generation requests in a retained log and distributes partitions across the quiz_ai_workers consumer group. That can later support audit, analytics, or independent notification consumers without changing the producer.",
         "Result", "I gained replay and high-throughput consumer-group scaling, at the price of more operational concepts. For only task dispatch, RabbitMQ could be simpler because acknowledgements, routing, retries, and dead-letter exchanges are first-class queue patterns.",
         ["How do RabbitMQ acknowledgements compare with Kafka offset commits?", "Would ordering requirements change the choice?", "What evidence would justify migrating brokers?"]),
        ("Why not use Redis Pub Sub when Redis is already part of the project?",
         "Durable versus transient messaging.",
         "Situation", "Using the existing Redis instance would reduce infrastructure count.",
         "Task", "Generation requests must survive a worker restart or temporary outage.",
         "Action", "I kept Redis focused on caching and shared rate-limit counters. Redis Pub/Sub does not retain messages for offline subscribers, whereas Kafka retains records for the consumer group.",
         "Result", "Worker downtime does not inherently erase queued requests. Redis Streams would be the fairer durable Redis alternative and could be a simpler choice at modest scale.",
         ["How do Redis Streams consumer groups work?", "When is Pub Sub appropriate?", "Which component currently depends most critically on Redis availability?"]),
        ("Why MongoDB rather than PostgreSQL for quiz data?",
         "Data-model fit, consistency needs, and awareness of document growth.",
         "Situation", "Gemini returns nested JSON with a variable number of question objects and option arrays.",
         "Task", "I wanted to persist and retrieve a quiz aggregate without mapping it across several relational tables.",
         "Action", "The worker stores the generated array directly in result, alongside topic, question count, status, and submissions in one quizzes document.",
         "Result", "The read path is simple and maps naturally to JSON APIs. The tradeoff is weaker relational constraints and document growth. PostgreSQL with JSONB would be attractive if reporting, transactional submissions, or relational ownership became dominant.",
         ["When would the 16 MB MongoDB document limit matter?", "Which fields deserve schema validation?", "Would you embed or reference submissions at scale?"]),
        ("Why use Node.js for the API but Python for the AI worker?",
         "Language selection based on service responsibility.",
         "Situation", "The HTTP layer and AI-processing layer have different responsibilities but share a database and event contract.",
         "Task", "I wanted a lightweight web API and a compact AI integration without coupling either service to the other language.",
         "Action", "Express handles HTTP, Google token verification, Redis, MongoDB, and Kafka production. Python uses google-genai, confluent-kafka, pymongo, and native JSON handling for the worker.",
         "Result", "Each service uses a suitable ecosystem and can be deployed independently. The choice is organizational rather than a raw performance claim; either language could technically implement both tiers.",
         ["What maintenance cost comes from a polyglot backend?", "How do you keep message schemas aligned?", "Would TypeScript improve the API?"]),
        ("Why is React suitable for this workflow, and what does it not solve?",
         "Frontend state management and transport-layer clarity.",
         "Situation", "Quiz cards must change when remote job state changes after the original submission.",
         "Task", "I needed the UI to represent loading, pending, completed, attempted, and leaderboard states.",
         "Action", "React hooks hold local state, effects perform initial fetches and polling, and conditional rendering disables the Attempt button until completion. React Router maps generation, library, attempt, and leaderboard views.",
         "Result", "The UI responds naturally to updated server state. React does not provide real-time delivery by itself; the current transport is Axios polling, which I would replace or augment with SSE or WebSockets at larger scale.",
         ["Why might SSE be preferable to WebSockets here?", "How would TanStack Query improve the polling code?", "What state belongs on the server rather than in React?"]),
    ]),
    ("Kafka Reliability and Distributed Consistency", [
        ("What delivery guarantee does the current Kafka consumer provide?",
         "Offset management and accurate reliability claims.",
         "Situation", "worker.py sets a group ID and offset reset policy but does not explicitly disable automatic commits or commit after processing.",
         "Task", "I need to reason about failures between consumption, Gemini, and MongoDB.",
         "Action", "With the client defaults, offsets can be committed independently of successful processing. The broad exception handler logs an error and continues.",
         "Result", "The current implementation does not provide a strong end-to-end at-least-once guarantee; a failed job can remain pending after its offset advances. I would disable auto-commit, update MongoDB successfully, then commit, accepting possible duplicates and making processing idempotent.",
         ["Why does commit-after-write create duplicates rather than losses?", "Can Kafka transactions include Gemini and MongoDB?", "What would at-most-once look like?"]),
        ("How would you make the worker idempotent?",
         "Duplicate delivery handling and safe side effects.",
         "Situation", "Manual commit after processing gives at-least-once behavior, so a crash after MongoDB update but before commit can redeliver the event.",
         "Task", "A duplicate must not regenerate or corrupt a completed quiz.",
         "Action", "I would atomically claim only records in pending or retryable state using findOneAndUpdate, set processing plus a lease and attempt ID, and skip a message when the document is already completed. The final update would include the expected processing token.",
         "Result", "Redelivery becomes safe at the database boundary. Gemini calls may still be repeated after a crash because an external model call cannot participate in the transaction, but duplicate database effects are controlled.",
         ["How does a lease recover from a dead worker?", "Would an idempotency key help with the Gemini provider?", "What fields would the conditional update include?"]),
        ("How would you fix the dual-write problem between MongoDB and Kafka?",
         "Transactional outbox reasoning.",
         "Situation", "index.js inserts pending and then calls sendQuizRequest. These are separate systems with no shared transaction.",
         "Task", "I must prevent an accepted database job from being silently stranded when Kafka publication fails.",
         "Action", "I would write the quiz document and an outbox record in one MongoDB transaction. A publisher process would read unpublished outbox records, send them to Kafka, and mark them published. Duplicate sends would be tolerated by an idempotent consumer.",
         "Result", "Every committed quiz has a durable publication intent, and temporary broker failure no longer loses the request. The design adds an outbox scanner and monitoring but closes the critical consistency gap.",
         ["Could change streams replace polling the outbox?", "What happens if publish succeeds but marking published fails?", "Why must the consumer still be idempotent?"]),
        ("How should malformed and permanently failing messages be handled?",
         "Poison-message containment and operational recovery.",
         "Situation", "The current worker skips malformed messages and catches all other exceptions without recording structured failure state.",
         "Task", "One poison event must not loop forever or leave users waiting without an explanation.",
         "Action", "I would validate the event schema before processing, classify transient and permanent failures, retry transient failures with exponential backoff, and send exhausted or invalid records to a dead-letter topic with quiz ID, reason, and attempt metadata. MongoDB would move to failed.",
         "Result", "The main consumer remains healthy, operators can inspect and replay dead letters, and the UI can show a terminal failure instead of indefinite pending.",
         ["Should validation errors be retried?", "How would you replay a DLQ safely?", "What data should never be written to error logs?"]),
        ("How do Kafka partitions affect ordering and scalability in this project?",
         "Partition-level concurrency and ordering guarantees.",
         "Situation", "Kafka assigns partitions, not individual records, to consumers within a group.",
         "Task", "I need enough partitions for worker parallelism while retaining any required ordering.",
         "Action", "Generation jobs are independent, so global ordering is unnecessary. I would create enough partitions for expected worker concurrency and optionally use quiz_id or a user key if related events later need per-key ordering.",
         "Result", "Workers scale up to the partition count. Adding consumers beyond that count provides no processing parallelism, and hot keys could still create uneven load.",
         ["What key does the current producer use?", "What happens during a consumer-group rebalance?", "How do you size partitions?"]),
    ]),
    ("Redis Caching and Rate Limiting", [
        ("Explain the cache-aside strategy implemented in the generation endpoint.",
         "Caching mechanics, key design, and fallbacks.",
         "Situation", "Repeated topics can waste Gemini quota and increase latency.",
         "Task", "The API should reuse generated work where possible without making Redis the source of truth.",
         "Action", "index.js constructs quiz topic and question count into a Redis key. It checks Redis first, falls back to MongoDB, then repopulates Redis with a 24-hour TTL. A new job ID is also cached after dispatch.",
         "Result", "Popular duplicate requests can avoid both a database scan and another Gemini call. MongoDB remains authoritative when cache entries expire or Redis is empty.",
         ["Is the key canonical enough?", "What happens after quiz content is edited?", "Should pending and completed results use the same TTL?"]),
        ("What correctness bugs exist in the current deduplication logic?",
         "Ability to audit one's own design rather than defend it blindly.",
         "Situation", "Redis keys include topic and count, but the MongoDB fallback queries only topic. A new pending ID is cached immediately.",
         "Task", "Duplicate detection should return the correct quiz variant and correct lifecycle state under concurrency.",
         "Action", "I would query by normalizedTopic plus numQuestions, add a unique compound index, and on cache hits read the document or cache a small status object instead of returning completed unconditionally. I would resolve duplicate-key races by returning the winner's ID.",
         "Result", "A 20-question request cannot incorrectly reuse a 10-question quiz, pending jobs remain visibly pending, and concurrent cache misses do not generate duplicate work.",
         ["Why is check-then-insert racy?", "Would a distributed lock be necessary with a unique index?", "How should case and whitespace be normalized?"]),
        ("Why back the rate limiter with Redis rather than process memory?",
         "Horizontal scaling and shared control state.",
         "Situation", "Each Express instance would otherwise maintain an independent request counter.",
         "Task", "The Gemini-facing endpoint needs a consistent limit as the API scales.",
         "Action", "startServer connects Redis before constructing express-rate-limit with RedisStore. The generation route allows five requests in five minutes using the shared store.",
         "Result", "Counters remain consistent across API replicas. In production I would combine IP limits with authenticated-user limits and apply a separate global admission limit tied to Gemini capacity.",
         ["What happens behind a reverse proxy if IP configuration is wrong?", "How should HTTP 429 responses communicate retry time?", "Should cached requests consume the same quota as new generation?"]),
        ("What should the API do if Redis is unavailable?",
         "Failure policy and graceful degradation.",
         "Situation", "The server currently waits for Redis during startup, making it part of readiness.",
         "Task", "I must decide whether cache and rate-limit failure should stop all service or degrade selected behavior.",
         "Action", "For caching, I can fall back to MongoDB. For rate limiting, failure-open risks cost and abuse, while failure-closed blocks legitimate use. I would choose explicitly based on risk, likely keep read endpoints available, protect new generation with a conservative local emergency limiter, and mark the instance degraded.",
         "Result", "The system preserves safe functionality while making the loss of global protection visible through health metrics and alerts.",
         ["When is failure-closed preferable?", "How do local fallback limits behave across replicas?", "Would you use separate Redis deployments for cache and controls?"]),
    ]),
    ("MongoDB Modeling and Data Integrity", [
        ("Evaluate the decision to embed submissions inside each quiz document.",
         "Aggregate design and document-growth tradeoffs.",
         "Situation", "The leaderboard is naturally scoped to one quiz, and the current route returns a quiz with its submissions.",
         "Task", "I wanted one read to support attempt detection and leaderboard display.",
         "Action", "Submissions are pushed into the quiz document and returned by GET /api/quizzes/:id. The frontend sorts them by score.",
         "Result", "This is simple for a small community application. At high participation, the array grows, rewrites become heavier, concurrent updates increase, and the document approaches MongoDB's size limit. I would move attempts to a collection keyed by quizId and userId, with indexes for ranking and uniqueness.",
         ["How would you query the top ten efficiently?", "What compound index enforces one attempt per user?", "Would you store attempt history or only the latest score?"]),
        ("Is the current score update atomic?",
         "Atomic database operations and race conditions.",
         "Situation", "The submit route first pulls the user's existing entry and then pushes a replacement in a second update.",
         "Task", "A retake should replace one user's score without exposing an inconsistent intermediate state.",
         "Action", "The current two-step sequence is not atomic as a unit. Concurrent submissions can interleave, and a read between operations can temporarily see no score. I would use a dedicated submissions collection with updateOne and upsert on quizId plus authenticated userId, or use a transaction if retaining the embedded model.",
         "Result", "The replacement becomes atomic and a unique index prevents duplicate active submissions.",
         ["Can arrayFilters solve this cleanly?", "When are MongoDB transactions justified?", "What write concern would you choose?"]),
        ("What indexes are missing from the current schema?",
         "Query-driven indexing rather than adding indexes generically.",
         "Situation", "The API queries users by email, quizzes by topic and ID, and lists all quizzes. A scalable design would also query status and recent records.",
         "Task", "I need predictable lookup and pagination performance while controlling write overhead.",
         "Action", "I would add a unique users.email index; a unique quizzes normalizedTopic plus numQuestions index; and indexes supporting status and createdAt pagination. If submissions move out, I would index quizId plus userId uniquely and quizId plus score for leaderboard reads.",
         "Result", "The common paths avoid collection scans and concurrency rules move into the database. I would validate each index with explain plans rather than indexing every field.",
         ["Why is _id already indexed?", "What is the cost of too many indexes?", "Why prefer cursor pagination over skip at scale?"]),
        ("How would you evolve the quiz schema safely?",
         "Schema versioning in a schemaless database.",
         "Situation", "Existing result data may be either an array or an object containing questions, as AttemptQuiz.jsx already handles both shapes.",
         "Task", "Future prompt or provider changes must not break older quizzes.",
         "Action", "I would add schemaVersion, validate new writes, keep readers backward compatible during migration, and run an idempotent migration for stored documents. Event payloads would also have an explicit version.",
         "Result", "Deployments can roll forward gradually, old data remains readable, and incompatible changes become deliberate rather than inferred from object shape.",
         ["How would you roll back a migration?", "Where should defaults be applied?", "Would MongoDB validation reject legacy records?"]),
    ]),
    ("Gemini Integration and AI Reliability", [
        ("How do you constrain and validate Gemini output?",
         "Defensive use of nondeterministic model output.",
         "Situation", "A model can return valid JSON that still violates the quiz contract.",
         "Task", "The worker needs exactly the requested number of unique multiple-choice questions, four options each, and an answer equal to one option.",
         "Action", "The prompt states those requirements and the SDK requests application/json. The current implementation then uses json.loads, which validates syntax only. I would add schema validation, exact count checks, answer membership, nonempty strings, duplicate detection, length limits, and content-safety policy checks.",
         "Result", "Only structurally usable quizzes reach completed. Invalid output can enter a bounded repair or regeneration path before the job becomes failed.",
         ["Why is JSON mode not enough?", "How would you detect semantically incorrect answers?", "Would temperature affect quiz quality and reproducibility?"]),
        ("How would you handle Gemini timeouts, quota errors, and invalid responses?",
         "Error classification, retry policy, and user-visible states.",
         "Situation", "Provider failures have different causes and should not all be retried identically.",
         "Task", "I need to recover from transient faults without creating retry storms or keeping jobs pending forever.",
         "Action", "I would set a request timeout, classify timeouts, 429s, 5xx errors, safety blocks, and validation failures, and retry only eligible categories with exponential backoff and jitter. I would honor provider retry guidance, cap attempts, record lastError and nextAttemptAt, and send exhausted work to a DLQ.",
         "Result", "Temporary provider issues recover automatically, permanent problems terminate visibly, and the UI can explain retrying or failed states.",
         ["Why add jitter?", "Should invalid JSON consume the same retry budget as a network timeout?", "How would you prevent a thundering herd after an outage?"]),
        ("How would you control Gemini cost at scale?",
         "Capacity planning and economic constraints.",
         "Situation", "Every uncached generation consumes provider quota and money, so worker autoscaling alone can increase cost rapidly.",
         "Task", "Throughput must remain within both technical and budget limits.",
         "Action", "I would measure tokens and cost per quiz, retain deduplication, impose user and global quotas, cap worker concurrency, batch no provider calls unless supported, set maximum question and prompt sizes, and expose queue delay when admission control activates.",
         "Result", "Kafka can buffer demand without allowing workers to exceed a controlled spend rate. Product policy and capacity are aligned instead of treating the queue as unlimited compute.",
         ["How would you set per-user quotas?", "Would cached quizzes be free to the user quota?", "What metric determines the worker concurrency cap?"]),
        ("What prompt-injection or content risks exist when the topic is user supplied?",
         "AI security and untrusted input handling.",
         "Situation", "The topic is interpolated directly into a prompt, so a malicious topic can attempt to override instructions or request harmful content.",
         "Task", "The system must treat both user input and model output as untrusted.",
         "Action", "I would constrain topic length and allowed characters where appropriate, separate instructions from user content using structured SDK fields, apply safety settings, validate the output schema, sanitize displayed content, and avoid placing secrets in prompts. I would log policy categories without retaining unnecessary sensitive text.",
         "Result", "Prompt injection cannot be eliminated by wording alone, but its impact is reduced through input limits, output enforcement, least privilege, and moderation.",
         ["Can JSON schema prevent harmful content?", "Is React escaping enough for every display context?", "What should be included in an abuse report?"]),
    ]),
    ("Frontend State Security and API Design", [
        ("Does Google login currently secure the API?",
         "Authentication versus client-side gating.",
         "Situation", "App.jsx sends the Google credential to /api/auth/google, and Express verifies it once before returning a user object.",
         "Task", "Protected operations should be tied to an authenticated server-side identity.",
         "Action", "The current React gate and localStorage profile improve the user flow but do not authorize subsequent API calls. Generation and submission routes accept requests without verifying a session or bearer token. I would issue an HttpOnly, Secure, SameSite session cookie or verify a token on every protected request and derive identity server-side.",
         "Result", "Users could no longer impersonate another email or bypass the UI by calling endpoints directly.",
         ["Why is localStorage not a trusted identity source?", "What CSRF protection does a cookie-based design need?", "Would you store Google access tokens?"]),
        ("What is wrong with computing and submitting the score in React?",
         "Trust boundaries and server-side integrity.",
         "Situation", "AttemptQuiz.jsx receives correct answers, computes the percentage in the browser, and posts the final score and email.",
         "Task", "Leaderboard data should be trustworthy even when clients are modified.",
         "Action", "I would omit correct answers from the attempt payload, accept selected option identifiers, load the canonical quiz on the server, compute the score there, and attach the authenticated user ID. The explanation or correct answer can be returned after submission if product rules permit.",
         "Result", "A user cannot submit an arbitrary 100 percent score or inspect all answers before attempting the quiz.",
         ["How would you support offline attempts?", "Should answer order be randomized?", "How do you prevent replayed submissions?"]),
        ("Assess the polling implementation in QuizLibrary.jsx.",
         "Effect lifecycle, network cost, and scalable update delivery.",
         "Situation", "The library starts a three-second interval whenever its local list contains a pending quiz and intends to stop after 20 polls.",
         "Task", "The UI needs completion updates without leaking intervals or overloading the API.",
         "Action", "The effect cleans up its interval, but because quizzes is a dependency, every response recreates the effect and resets the local pollCount. It also fetches the entire collection for every user. I would poll a specific job with a stable retry counter, use AbortController for unmounts, add backoff and visibility awareness, or use SSE.",
         "Result", "The browser performs bounded, targeted requests and completion latency remains low without multiplying full-library reads.",
         ["Why can pollCount fail to reach 20?", "How do browser background tabs affect intervals?", "What should happen after the timeout?"]),
        ("How would you redesign the API responses for the quiz library?",
         "Resource shaping, pagination, and least-data delivery.",
         "Situation", "GET /api/quizzes/all currently returns complete documents, potentially including every question and submission.",
         "Task", "The library only needs summary fields, while attempt and leaderboard views need different projections.",
         "Action", "I would add paginated summary endpoints returning ID, topic, count, status, and attempt metadata; a separate attempt endpoint without answers; and a paginated leaderboard endpoint. Cursor pagination by createdAt and _id would replace unbounded toArray.",
         "Result", "Payloads stay bounded, sensitive answers are not exposed in list responses, and each screen receives only the data it needs.",
         ["Why is projection valuable even with indexes?", "How would you version the API?", "What status code should quiz creation return?"]),
    ]),
    ("Scalability Observability and Production Readiness", [
        ("Ten thousand users request quizzes at once. What bottlenecks first?",
         "Capacity reasoning based on actual service behavior.",
         "Situation", "The API can enqueue faster than a single worker can call an externally quota-limited LLM.",
         "Task", "I must identify the first constrained stage and scale without moving the problem downstream.",
         "Action", "The likely first bottleneck is Gemini quota plus the single synchronous worker, visible as Kafka consumer lag. The next avoidable load is every client polling /api/quizzes/all. I would partition the topic, add consumers within quota, autoscale from lag, introduce admission control, use per-job updates, paginate MongoDB reads, and project only summary data.",
         "Result", "Kafka absorbs the spike while completion time grows predictably. Scaling decisions follow lag, provider latency, database latency, and error metrics rather than raw HTTP traffic alone.",
         ["How would you estimate queue wait time?", "What if MongoDB becomes the bottleneck after adding workers?", "Why can adding consumers worsen 429 errors?"]),
        ("What observability would you implement across this system?",
         "Operating distributed systems and diagnosing partial failure.",
         "Situation", "A quiz crosses several processes and external services, while current logging is mostly unstructured console output.",
         "Task", "Operators need to locate delays and failures by quiz ID.",
         "Action", "I would propagate quiz_id and a request correlation ID through HTTP logs, Kafka headers, worker logs, and database updates. Metrics would include request rate, cache hit rate, publish failures, consumer lag, generation duration, provider error categories, retry count, stuck-job age, MongoDB latency, and polling traffic. Distributed tracing could connect publish and consume spans.",
         "Result", "An alert can distinguish broker backlog, provider throttling, database degradation, and frontend polling load rather than reporting only that generation is slow.",
         ["Which metrics are RED and which are USE?", "What service-level objective would you set?", "How do you avoid high-cardinality metric labels?"]),
        ("How would you deploy and scale the three tiers independently?",
         "Stateless services, configuration, and deployment topology.",
         "Situation", "The frontend, API, and worker have distinct resource profiles and scaling signals.",
         "Task", "A production deployment should change worker capacity without redeploying the web tier.",
         "Action", "I would serve the Vite build from static hosting or a CDN, run multiple stateless Express replicas behind a load balancer, and deploy Python workers separately. Secrets remain in a secret manager, health checks distinguish readiness and liveness, and Kafka lag drives worker scaling within Gemini limits.",
         "Result", "Static traffic, HTTP concurrency, and AI throughput scale independently, reducing cost and failure coupling.",
         ["Is the API truly stateless today?", "How do Redis and MongoDB connection pools scale?", "What is your rollback strategy?"]),
        ("How would you test this architecture beyond unit tests?",
         "Testing strategy for contracts, failure modes, and asynchronous flows.",
         "Situation", "The repository currently has no implemented automated test script for the API, and the worker depends on live external systems.",
         "Task", "I need confidence in service contracts and failure recovery without calling Gemini for every test.",
         "Action", "I would add API unit and integration tests with disposable MongoDB and Redis, contract tests for the Kafka event schema, worker tests with a fake Gemini client, and end-to-end tests that wait for a state transition. Fault tests would cover publish failure, duplicate delivery, malformed model JSON, timeouts, and MongoDB update failure. A small staging suite would verify the real provider.",
         "Result", "Most behavior becomes deterministic and inexpensive to test, while a limited provider test catches SDK or model integration changes.",
         ["How do you avoid flaky polling tests?", "What should be mocked versus containerized?", "How would you test idempotency?"]),
        ("What would you change first before presenting this as production ready?",
         "Prioritization by risk rather than feature visibility.",
         "Situation", "The prototype demonstrates the core asynchronous path, but several gaps affect security and job correctness.",
         "Task", "I must sequence improvements that protect users and prevent lost work.",
         "Action", "First I would enforce authentication on protected APIs and calculate scores server-side. Next I would fix consumer commits, failed states, retries, idempotency, and the MongoDB-Kafka outbox. Then I would correct deduplication, add validation and indexes, reshape list APIs, improve polling, and add tests and observability.",
         "Result", "The roadmap addresses trust and data-loss risks before cosmetic or speculative scaling work.",
         ["Why prioritize security above performance?", "Which change has the best effort-to-risk ratio?", "What can remain intentionally simple for an MVP?"]),
    ]),
]

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)

def set_cell_border(cell, color='D9D9D9', size='6'):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.first_child_found_in('w:tcBorders')
    if borders is None:
        borders = OxmlElement('w:tcBorders'); tcPr.append(borders)
    for edge in ('top','left','bottom','right','insideH','insideV'):
        tag = 'w:' + edge
        el = borders.find(qn(tag))
        if el is None:
            el = OxmlElement(tag); borders.append(el)
        el.set(qn('w:val'),'single'); el.set(qn('w:sz'),size); el.set(qn('w:color'),color)

def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement('w:tblHeader')
    tblHeader.set(qn('w:val'), 'true')
    trPr.append(tblHeader)

def keep_with_next(p):
    p.paragraph_format.keep_with_next = True

doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.7); sec.bottom_margin = Inches(0.65)
sec.left_margin = Inches(0.85); sec.right_margin = Inches(0.85)

styles = doc.styles
styles['Normal'].font.name = 'Aptos'; styles['Normal'].font.size = Pt(10)
styles['Normal']._element.rPr.rFonts.set(qn('w:ascii'),'Aptos'); styles['Normal']._element.rPr.rFonts.set(qn('w:hAnsi'),'Aptos')
styles['Normal'].paragraph_format.space_after = Pt(5)
styles['Normal'].paragraph_format.line_spacing = 1.08
for name, size, before, after in [('Title',27,0,10),('Heading 1',17,14,7),('Heading 2',13,10,5),('Heading 3',11,8,3)]:
    s=styles[name]; s.font.name='Aptos Display'; s.font.size=Pt(size); s.font.color.rgb=RGBColor(0,0,0); s.font.bold=True
    s._element.rPr.rFonts.set(qn('w:ascii'),'Aptos Display'); s._element.rPr.rFonts.set(qn('w:hAnsi'),'Aptos Display')
    s.paragraph_format.space_before=Pt(before); s.paragraph_format.space_after=Pt(after); s.paragraph_format.keep_with_next=True

title = doc.add_paragraph(style='Title'); title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.add_run('AI Quiz Engine Mock Interview Handbook')
sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r=sub.add_run('Code grounded system design questions and STAR answers'); r.bold=True; r.font.size=Pt(13)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p.add_run('Prepared for campus placement interviews').italic=True

doc.add_paragraph()
p=doc.add_paragraph()
p.add_run('Purpose. ').bold=True
p.add_run('This handbook prepares you to explain the architecture that is actually present in the AI Quiz Engine repository. It emphasizes design choices, service boundaries, reliability, security, scalability, and honest discussion of current limitations. The strongest interview answer distinguishes what the code does today from what you would add for production.')

doc.add_heading('Implemented Architecture at a Glance', level=1)
table=doc.add_table(rows=1, cols=3); table.autofit=False
widths=[Inches(1.55),Inches(2.0),Inches(3.45)]
for i,(txt,w) in enumerate(zip(['Layer','Technology','Implemented responsibility'],widths)):
    c=table.rows[0].cells[i]; c.width=w; c.text=txt; set_cell_shading(c,'1F4E78'); set_cell_border(c)
    for run in c.paragraphs[0].runs: run.font.color.rgb=RGBColor(255,255,255); run.bold=True
    c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
set_repeat_table_header(table.rows[0])
rows=[
('Frontend','React 18 and Vite','Google login UI, quiz generation form, library polling, quiz attempt, and leaderboard.'),
('API','Node.js and Express','Google token verification, quiz endpoints, MongoDB access, Kafka production, Redis cache, and rate limiting.'),
('Messaging','Apache Kafka on Aiven','generation_requests topic separates HTTP acceptance from AI processing.'),
('Worker','Python','Consumes Kafka, calls Gemini 2.5 Flash, parses JSON, and updates MongoDB.'),
('Data','MongoDB Atlas','Stores users, quiz lifecycle state, generated questions, and embedded submissions.'),
('Fast state','Redis or Valkey','Caches quiz IDs and backs the distributed generation rate limiter.'),
]
for idx,row in enumerate(rows):
    cells=table.add_row().cells
    for i,(txt,w) in enumerate(zip(row,widths)):
        cells[i].width=w; cells[i].text=txt; set_cell_border(cells[i]); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if idx%2: set_cell_shading(cells[i],'EAF2F8')

doc.add_heading('Interview Accuracy Rules', level=1)
rules=[
"Say Node and Express API with a Python AI worker. Do not describe the entire backend as Python.",
"Say the frontend uses HTTP polling. It does not consume Kafka events and does not currently use WebSockets or Server Sent Events.",
"Do not claim automatic retries, a dead letter queue, manual offset commits, or exactly once processing. Those are production improvements.",
"Google login currently verifies identity only at the login endpoint. The remaining APIs are not protected by a verified session or token.",
"Scores are calculated in React and therefore cannot be treated as secure leaderboard data.",
"MongoDB stores user profiles, not durable server-side login sessions. The browser retains the returned profile in localStorage.",
]
for rule in rules: doc.add_paragraph(rule, style='List Bullet')

doc.add_heading('How to Use the STAR Answers', level=1)
doc.add_paragraph('Use Situation and Task to frame the engineering constraint, spend most of the answer on Action, and finish with the Result and the tradeoff. In follow-up discussion, explicitly separate the current implementation from the production design you would build next.')

qnum=0
for section_title, questions in sections:
    section_heading = doc.add_heading(section_title, level=1)
    section_heading.paragraph_format.page_break_before = True
    for q in questions:
        qnum += 1
        question, signal, l1, situation, l2, task, l3, action, l4, result, probes = q
        h=doc.add_heading(f'Question {qnum}', level=2)
        p=doc.add_paragraph(); keep_with_next(p)
        r=p.add_run(question); r.bold=True; r.font.size=Pt(11)
        p=doc.add_paragraph(); p.add_run('The Signal  ').bold=True; p.add_run(signal)
        p=doc.add_paragraph(); p.add_run('Ideal Answer').bold=True; keep_with_next(p)
        for label,text in [(l1,situation),(l2,task),(l3,action),(l4,result)]:
            p=doc.add_paragraph(style='List Bullet')
            p.paragraph_format.left_indent=Inches(0.25); p.paragraph_format.first_line_indent=Inches(-0.15)
            p.add_run(label + '  ').bold=True; p.add_run(text)
        p=doc.add_paragraph(); p.add_run('Likely Follow Up Probes').bold=True; keep_with_next(p)
        for probe in probes:
            pp=doc.add_paragraph(probe, style='List Bullet 2'); pp.paragraph_format.space_after=Pt(1)

rapid_heading = doc.add_heading('Rapid Fire Technical Questions', level=1)
rapid_heading.paragraph_format.page_break_before = True
rapid=[
('What status code should POST /api/quizzes return for a newly queued job?','202 Accepted is more precise than a generic 200 because processing continues asynchronously. Include the job resource URL or ID.'),
('Why is ObjectId converted to a string in Kafka?','JSON transports a portable string representation. The worker converts it back to bson.ObjectId for the MongoDB update.'),
('What does auto.offset.reset earliest do?','It controls where a group begins only when it has no valid committed offset. It is not a retry policy for processing failures.'),
('Why use a consumer group?','Consumers sharing quiz_ai_workers divide partitions so each group member handles a subset. A different group would receive its own copy of the retained stream.'),
('What does response_mime_type application/json guarantee?','It strongly guides response formatting, but application code must still validate syntax, shape, values, count, and domain correctness.'),
('Why start dependencies before app.listen?','The API avoids accepting requests before MongoDB, Kafka, Redis, and the limiter are initialized. Readiness becomes clearer, although Kafka connection errors should be rethrown rather than swallowed.'),
('What is wrong with sendQuizRequest swallowing its exception?','index.js may continue, cache the ID, and report success even though no event was published, leaving a permanently pending quiz.'),
('Why is GET /api/quizzes/all risky at scale?','It is unbounded and returns complete documents. Payload and database work grow with quizzes, generated results, and embedded submissions.'),
('Why is CORS with default open configuration a concern?','Any origin may call the API in the current setup. Production should allow only trusted origins and coordinate this with cookie or token authentication.'),
('Why validate numQuestions server side?','The current code accepts arbitrary numeric values. Limits prevent negative, excessive, noninteger, or cost-amplifying generation requests.'),
('What is the purpose of a TTL on the Redis cache key?','It bounds staleness and storage. It does not delete the MongoDB quiz; cache-aside repopulates on a future miss.'),
('What is a cache stampede here?','Many concurrent misses for the same topic can all reach MongoDB or publish generation work. A unique database constraint is the essential correctness guard; request coalescing can reduce load.'),
('What does a Kafka DLQ contain?','The original event plus safe error metadata, schema version, attempt count, timestamps, and correlation ID, with secrets and sensitive provider payloads excluded.'),
('How would you secure secrets?','Keep broker, database, Google, Redis, and Gemini credentials in a platform secret manager, rotate them, scope access per service, and never expose them through Vite variables.'),
('What would you monitor in Redis?','Latency, connection errors, reconnects, memory, eviction, key hit rate, limiter operations, and saturation.'),
('What would you monitor in MongoDB?','Operation latency, connection-pool utilization, slow queries, index use, document growth, replication health, and write errors.'),
('What is backpressure in this system?','Kafka lag grows when accepted generation rate exceeds safe worker and Gemini throughput. Admission control and user-visible queued status prevent unbounded expectations.'),
('Why can retries create a retry storm?','Many workers can retry simultaneously after an outage. Exponential backoff, jitter, Retry-After handling, concurrency caps, and circuit breaking spread the load.'),
('Why use projection?','A library query can omit result and submissions, reducing network transfer, serialization, and memory even when an index locates records efficiently.'),
('What is the strongest concise project summary?','I built a React client and Node Express API that enqueue AI quiz jobs to Kafka. A Python Gemini worker processes them and stores lifecycle state in MongoDB, with Redis caching and distributed rate limiting. The current UI observes completion through polling.'),
]
for i,(qq,aa) in enumerate(rapid,1):
    p=doc.add_paragraph(); p.add_run(f'{i}. {qq}').bold=True; keep_with_next(p)
    doc.add_paragraph(aa)

doc.add_heading('Code Reference Map', level=1)
refs=[
('api_service/index.js','HTTP routes, Google verification, quiz state creation, cache logic, rate limiting, and MongoDB reads and writes.'),
('api_service/kafka.js','KafkaJS producer configuration and generation_requests publication.'),
('api_service/redis.js','Redis connection, keepalive, reconnect strategy, and error handling.'),
('api_service/db.js','MongoDB client and quiz_engine database connection.'),
('quiz_worker/worker.py','Health endpoint, Kafka consumer, Gemini prompt and call, JSON parsing, and completion update.'),
('Frontend/src/App.jsx','Google login flow, localStorage profile persistence, navigation, and routes.'),
('Frontend/src/pages/QuizGenerator.jsx','Generation request form and immediate status messaging.'),
('Frontend/src/pages/QuizLibrary.jsx','Initial quiz fetch, pending detection, polling, and attempt controls.'),
('Frontend/src/pages/AttemptQuiz.jsx','Quiz fetch, browser-side scoring, and result submission.'),
('Frontend/src/pages/Leaderboard.jsx','Submission fetch and client-side descending score sort.'),
]
for f,d in refs:
    p=doc.add_paragraph(); p.add_run(f).bold=True; p.add_run('  ' + d)

doc.add_heading('Final Interview Strategy', level=1)
doc.add_paragraph('Lead with the implemented flow, then name one deliberate tradeoff and one improvement. Interviewers usually respond better to an accurate limitation with a credible fix than to an exaggerated reliability claim. For this project, the most important themes are decoupling through Kafka, MongoDB as durable job state, polling as the current update mechanism, Redis for cost control, and the remaining work required for secure and reliable production operation.')

footer = doc.sections[0].footer
fp=footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
run=fp.add_run('AI Quiz Engine Mock Interview Handbook'); run.font.size=Pt(8); run.font.color.rgb=RGBColor(100,100,100)

props=doc.core_properties
props.title='AI Quiz Engine Mock Interview Handbook'
props.subject='Campus placement system design interview preparation'
props.author='Prakash Shaw'
props.keywords='AI Quiz Engine, Kafka, MongoDB, Redis, React, Express, Gemini, system design'
doc.save(OUT)
print(OUT)
