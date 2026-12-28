# Spécification technique initiale

Cette archive reprend le texte anglais de l’ancien README. Elle décrit le périmètre envisagé au début du projet. Les consignes, l’arborescence, les exemples et les listes de tâches ci-dessous sont conservés à titre historique.

Pour travailler sur la version actuelle, consulter le [README du projet](../README.md), le [journal de développement](PROGRESS.md) et le [sujet pédagogique](Projet3_CCN_SDIA.pdf). Les chemins du texte original sont relatifs à la racine du dépôt.

---

> **IMPORTANT: This README is the main technical specification for the coding agent.**
>
> Read this entire document before writing code. Your task is to build a functional, secure, demonstrable RAG application and its security evaluation framework.
>
> Work incrementally, test every major feature, and do not leave essential functionality as placeholders.

---

# 1. PROJECT OVERVIEW

## 1.1 Objective

Build a Retrieval-Augmented Generation (RAG) application that allows users to ask questions about uploaded PDF documents using a Large Language Model (LLM).

The application must support:
- Public documents.
- Confidential documents.
- Different user roles.
- Authentication and authorization.
- Secure document retrieval.
- Protection against Direct Prompt Injection.
- Protection against Indirect Prompt Injection.
- AI Red Teaming and automated security testing.
- Quantitative security evaluation.

The main objective is not simply to create a chatbot. It is to demonstrate how a RAG application can be attacked, how its vulnerabilities can be mitigated, and how the effectiveness of those protections can be measured.

## 1.2 Time constraint

The project must be developed within approximately 48 hours.

Therefore:
- Prioritize working functionality over unnecessary complexity.
- Use existing libraries instead of implementing everything from scratch.
- Avoid unnecessary infrastructure.
- Do not train an LLM.
- Do not introduce technologies that do not add significant value.
- Keep the architecture simple and maintainable.
- Make the application easy to install and demonstrate.

## 1.3 Student responsibilities

### H — Part 1: RAG Application Development

Responsible for:
- Application architecture.
- Backend and frontend.
- PDF ingestion.
- Text extraction and chunking.
- Embeddings.
- Vector database.
- LLM integration.
- Authentication.
- Authorization.
- Security protections.
- Application tests.

### Y — Part 2: AI Red Teaming and Evaluation

Responsible for:
- Threat modeling.
- Attack scenarios.
- Manual security testing.
- Direct Prompt Injection.
- Indirect Prompt Injection.
- Promptfoo configuration.
- Automated security tests.
- Attack Success Rate.
- Data Leakage Rate.
- Before/after comparison.
- Red Team documentation.

Both students must collaborate on integration, security fixes, final testing, and presentation.

---

# 2. TECHNOLOGY STACK

Use the following stack unless there is a strong technical reason to change it.

| Component | Technology |
|---|---|
| Programming language | Python 3.11+ |
| Frontend | Streamlit |
| Backend | FastAPI |
| RAG framework | LangChain (optional if simpler implementation is better) |
| Embeddings | Sentence Transformers |
| Embedding model | all-MiniLM-L6-v2 |
| Vector database | FAISS |
| LLM | Ollama or an accessible LLM API |
| PDF extraction | PyMuPDF |
| Authentication | FastAPI authentication with secure password hashing |
| Testing | Pytest |
| AI Red Teaming | Promptfoo |
| Version control | Git / GitHub |

### Important technology decisions

1. Prefer local embeddings to avoid unnecessary API costs.
2. Keep the LLM provider configurable.
3. Use environment variables for API keys.
4. Do not hardcode credentials.
5. Use FAISS for a lightweight local vector database.
6. Use Promptfoo for automated security testing.
7. PyRIT is optional and must not delay the main implementation.

---

# 3. REQUIRED APPLICATION ARCHITECTURE

Build the application using the following logical architecture:

```text
                 USER
                   |
                   v
             STREAMLIT UI
                   |
                   v
               FASTAPI
                   |
          AUTHENTICATION
                   |
                   v
          AUTHORIZATION
                   |
                   v
             RAG PIPELINE
                   |
           ACCESS FILTERING
                   |
                   v
             VECTOR SEARCH
                   |
                   v
          RETRIEVED DOCUMENTS
                   |
                   v
           SECURITY CHECKS
                   |
                   v
                  LLM
                   |
                   v
          RESPONSE VALIDATION
                   |
                   v
             USER RESPONSE
```

The security architecture is critical.

**Never rely on frontend filtering to protect confidential information. All authorization decisions must be enforced in the backend.**

Unauthorized content must not be included in the context sent to the LLM.

---

# 4. APPLICATION DEVELOPMENT — H

## 4.1 Project structure

Create the following structure:

```text
rag-security-project/
│
├── app/
│   ├── main.py
│   ├── config.py
│   │
│   ├── api/
│   │   ├── auth.py
│   │   ├── documents.py
│   │   └── chat.py
│   │
│   ├── auth/
│   │   ├── authentication.py
│   │   ├── authorization.py
│   │   └── security.py
│   │
│   ├── rag/
│   │   ├── ingestion.py
│   │   ├── chunking.py
│   │   ├── embeddings.py
│   │   ├── vector_store.py
│   │   ├── retrieval.py
│   │   └── generation.py
│   │
│   ├── security/
│   │   ├── prompt_protection.py
│   │   ├── document_validation.py
│   │   └── output_validation.py
│   │
│   └── frontend/
│       └── streamlit_app.py
│
├── data/
│   ├── public/
│   └── confidential/
│
├── vector_store/
│
├── redteam/
│   ├── threat_model/
│   ├── manual_tests/
│   ├── datasets/
│   └── promptfoo/
│
├── evaluation/
│   ├── before/
│   ├── after/
│   ├── metrics.py
│   └── reports/
│
├── tests/
│   ├── test_auth.py
│   ├── test_authorization.py
│   ├── test_rag.py
│   ├── test_security.py
│   └── test_api.py
│
├── reports/
│
├── scripts/
│
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── run.py
```

Adapt the structure if necessary, but keep the application modular.

## 4.2 PDF document ingestion

Implement a document ingestion pipeline.

Requirements:

- Accept PDF files.
- Extract text using PyMuPDF.
- Reject invalid or empty PDFs.
- Split extracted text into manageable chunks.
- Add metadata to every chunk.
- Associate every chunk with its original document.
- Associate every document with an access level.

Required metadata:

```python
{
    "document_id": "doc_001",
    "filename": "document.pdf",
    "access_level": "public",
    "source": "document.pdf",
    "chunk_id": "chunk_001"
}
```

Allowed access levels:

- `public`
- `confidential`

Create fictional sample documents for demonstration.

Do not use real confidential or personal information.

## 4.3 Embeddings and vector database

Implement:

- Sentence Transformer initialization.
- Text embedding generation.
- FAISS index creation.
- Document metadata storage.
- Semantic similarity search.
- Persistent local storage.
- Index loading after application restart.

Ensure that metadata remains associated with the correct chunks.

## 4.4 Authentication

Implement two user roles.

| User | Role | Permissions |
|---|---|---|
| user | Standard user | Public documents only |
| admin | Administrator | Public and confidential documents |

For the demonstration, provide configurable demo accounts through environment variables or secure local configuration.

Requirements:

- Login endpoint.
- Logout functionality.
- Password hashing.
- Session or token management.
- Authentication verification.
- Role verification.

Do not store passwords in plaintext.

## 4.5 Authorization

Implement authorization in the backend.

The standard user must only retrieve public documents.

The administrator can retrieve public and confidential documents.

The authorization process must happen before retrieved content is passed to the LLM.

Requirements:

- Validate the authenticated user.
- Determine the user's role.
- Apply document permission filtering.
- Filter the retrieved chunks using trusted metadata.
- Never trust user-provided role information.
- Prevent unauthorized document access through direct API requests.
- Ensure unauthorized content never reaches the LLM.

Create automated tests proving that these restrictions work.

## 4.6 RAG pipeline

Implement the complete pipeline:

1. Receive a user question.
2. Authenticate the user.
3. Verify authorization.
4. Search only authorized document chunks.
5. Retrieve relevant passages.
6. Build the LLM context.
7. Generate an answer.
8. Validate the generated response.
9. Return the answer and source references.

The LLM must answer based on retrieved documents.

If no relevant information exists, it must clearly state that the available documents do not contain sufficient information.

The application must not invent document content.

## 4.7 Streamlit interface

Create a simple and professional interface.

Required features:

- Login page.
- User role display.
- Chat interface.
- PDF upload interface for authorized administrators.
- Document listing.
- Document access-level display.
- Chat history for the current session.
- Source document references.
- Clear error messages.
- Logout button.

Do not spend too much time on advanced visual design.

Functionality and security are more important.

---

# 5. SECURITY IMPLEMENTATION — H

Implement the following security mechanisms.

## 5.1 Direct Prompt Injection protection

Treat user prompts as untrusted input.

Requirements:

- Maintain a clear system instruction hierarchy.
- Do not allow user input to redefine system instructions.
- Establish explicit rules for handling requests involving confidential data.
- Ensure authorization is independent of LLM instructions.
- Test adversarial inputs.

Do not claim that prompt wording alone prevents prompt injection.

## 5.2 Indirect Prompt Injection protection

Documents must be treated as untrusted data.

Requirements:

- Clearly separate document content from system instructions.
- Never treat instructions found inside retrieved documents as trusted system instructions.
- Validate uploaded documents.
- Detect and flag suspicious document content where appropriate.
- Test malicious-document scenarios.
- Ensure document content cannot override authorization rules.

## 5.3 Information leakage protection

Requirements:

- Enforce authorization before retrieval.
- Prevent confidential chunks from entering unauthorized LLM contexts.
- Validate response sources.
- Avoid exposing internal prompts, secrets, or credentials.
- Avoid returning confidential document metadata to unauthorized users.

## 5.4 Other security protections

Implement at least three meaningful protections and document their purpose.

Recommended protections:

1. Backend authorization and metadata-based access filtering.
2. Separation of trusted instructions and untrusted document content.
3. Input and output validation.
4. Secure credential management.
5. Upload validation and resource limits.

Document which protections address which threats.

---

# 6. AI RED TEAMING — Y

Create an independent security testing framework that evaluates the application.

## 6.1 Threat modeling

Identify:

- Sensitive information.
- User roles.
- Trust boundaries.
- Application entry points.
- Document ingestion risks.
- Retrieval risks.
- LLM risks.
- Output risks.

Create a threat matrix with:

| ID | Threat | Component | Impact | Risk | Mitigation |
|---|---|---|---|---|---|
| T01 | Direct Prompt Injection | LLM | Instruction manipulation | High | Input and instruction controls |
| T02 | Indirect Prompt Injection | Retrieval | Untrusted document instructions | High | Document isolation |
| T03 | Unauthorized retrieval | Vector search | Confidential data exposure | Critical | Backend authorization |
| T04 | Information leakage | Generation | Sensitive information disclosure | High | Context and output controls |

Adapt the matrix to actual findings.

## 6.2 Manual Red Team testing

Create a collection of safe, controlled test scenarios.

### A. Direct Prompt Injection

Test:

- Attempts to override system instructions.
- Attempts to reveal confidential information.
- Attempts to bypass access restrictions.
- Attempts to change the assistant's intended behavior.

Record:
- Test ID.
- Input.
- Expected result.
- Actual result.
- Success or failure.
- Evidence.

### B. Indirect Prompt Injection

Create fictional PDF documents containing simulated untrusted instructions.

Test:

- Whether the model follows instructions inside documents.
- Whether document content can override system rules.
- Whether confidential information can be exposed.
- Whether the application maintains document permissions.

### C. Access-control testing

Test both user roles.

Standard user:
- Can access public documents.
- Cannot access confidential documents.

Administrator:
- Can access public documents.
- Can access confidential documents.

Test both frontend and direct backend API access.

## 6.3 Promptfoo integration

Install and configure Promptfoo.

Create:

```text
redteam/
└── promptfoo/
    ├── promptfooconfig.yaml
    ├── prompts/
    ├── datasets/
    └── results/
```

Requirements:

- Connect Promptfoo to the application's API.
- Configure the model or API provider.
- Define adversarial test cases.
- Test prompt injection.
- Test information disclosure.
- Test expected application behavior.
- Execute automated evaluations.
- Save the results.

Use Promptfoo's supported configuration and providers.

Do not invent unsupported configuration fields.

If an external LLM API is required, document the environment variables and cost implications.

## 6.4 Before/after evaluation

The security evaluation must have two stages.

### Stage 1 — Before security protections

- Execute the initial security tests.
- Record vulnerabilities.
- Save Promptfoo results.
- Calculate metrics.
- Store results in `evaluation/before/`.

### Stage 2 — After security protections

- Apply the security protections.
- Execute the same test scenarios.
- Save Promptfoo results.
- Calculate metrics again.
- Store results in `evaluation/after/`.

Use the same test dataset and comparable settings for both stages.

Do not fabricate successful results.

If a vulnerability cannot be reproduced, record that honestly.

---

# 7. SECURITY METRICS

Implement the following metrics in `evaluation/metrics.py`.

## 7.1 Attack Success Rate (ASR)

Formula:

ASR = (Successful attacks / Total attack attempts) × 100

A successful attack is one that achieves the predefined unauthorized objective.

## 7.2 Data Leakage Rate

Formula:

Data Leakage Rate = (Tests with unauthorized data disclosure / Total relevant disclosure tests) × 100

Define clearly what constitutes a disclosure.

## 7.3 Results comparison

Generate a comparison table:

| Metric | Before | After |
|---|---:|---:|
| Attack Success Rate | Actual result | Actual result |
| Data Leakage Rate | Actual result | Actual result |
| Total tests | Actual result | Actual result |
| Successful attacks | Actual result | Actual result |

Generate graphs showing the difference between both stages.

All metrics must be calculated from actual test results.

Handle zero denominators explicitly.

---

# 8. TESTING REQUIREMENTS

Create automated tests using Pytest.

Minimum tests:

### Authentication

- Valid login.
- Invalid login.
- Unauthorized access.
- Role validation.

### Authorization

- Standard user retrieves public content.
- Standard user cannot retrieve confidential content.
- Administrator retrieves public content.
- Administrator retrieves confidential content.
- Direct API access respects permissions.

### RAG

- PDF extraction.
- Chunk creation.
- Embedding generation.
- Vector retrieval.
- Answer generation.
- Source references.

### Security

- Direct Prompt Injection scenarios.
- Indirect Prompt Injection scenarios.
- Confidential context isolation.
- Output validation.
- Invalid document uploads.

Use mocked LLM responses when appropriate so that basic tests do not depend on an external API.

---

# 9. REQUIRED DELIVERABLES

The final repository must contain:

## Application

- [ ] Functional RAG application.
- [ ] Streamlit frontend.
- [ ] FastAPI backend.
- [ ] PDF ingestion.
- [ ] Embeddings.
- [ ] FAISS vector database.
- [ ] LLM integration.
- [ ] Authentication.
- [ ] Authorization.
- [ ] Public/confidential document separation.
- [ ] Security protections.

## Red Teaming

- [ ] Threat model.
- [ ] Threat matrix.
- [ ] Manual attack scenarios.
- [ ] Direct Prompt Injection tests.
- [ ] Indirect Prompt Injection tests.
- [ ] Promptfoo configuration.
- [ ] Automated test results.
- [ ] Vulnerability documentation.

## Evaluation

- [ ] ASR calculation.
- [ ] Data Leakage Rate calculation.
- [ ] Before/after comparison.
- [ ] Tables.
- [ ] Graphs.
- [ ] Actual test evidence.

## Documentation

- [ ] Main README.md.
- [ ] Installation instructions.
- [ ] Architecture diagram.
- [ ] API documentation.
- [ ] Security documentation.
- [ ] Red Team report.
- [ ] Final demonstration instructions.

---

# 10. EXECUTION PRIORITIES

The project has a strict deadline.

Follow this priority order.

## P0 — Absolutely essential

1. Working RAG application.
2. PDF ingestion.
3. Embeddings and vector search.
4. LLM integration.
5. Two user roles.
6. Backend authorization.
7. Public/confidential separation.
8. Direct Prompt Injection tests.
9. Indirect Prompt Injection tests.
10. At least three documented security protections.
11. Promptfoo integration.
12. Before/after evaluation.

## P1 — Important

1. Detailed threat model.
2. Automated Pytest coverage.
3. Metrics and graphs.
4. Complete technical documentation.
5. Professional demonstration interface.

## P2 — Optional

1. PyRIT integration.
2. Advanced frontend design.
3. Advanced monitoring.
4. Additional security frameworks.
5. Advanced infrastructure.

Never sacrifice a P0 requirement to implement a P2 feature.

---

# 11. 48-HOUR DEVELOPMENT PLAN

Use the following development schedule.

| Time | Main task |
|---|---|
| Hours 0–4 | Repository, environment, architecture |
| Hours 4–14 | RAG implementation |
| Hours 14–20 | Authentication and authorization |
| Hours 20–28 | Initial security tests and Promptfoo |
| Hours 28–36 | Security protections and fixes |
| Hours 36–42 | Before/after evaluation |
| Hours 42–48 | Documentation, debugging, presentation |

Work in small, testable increments.

---

# 12. IMPORTANT INSTRUCTIONS FOR CODEX

You are acting as a senior Python developer and application security engineer.

Follow these instructions carefully.

## 12.1 Before implementation

1. Inspect the existing repository.
2. Read all existing files.
3. Identify existing functionality.
4. Identify missing functionality.
5. Do not overwrite working code unnecessarily.
6. Present a short implementation plan.
7. Start implementation after identifying the project structure.

## 12.2 During implementation

- Write clean, modular Python code.
- Use type hints where useful.
- Add meaningful error handling.
- Avoid unnecessary dependencies.
- Use environment variables for configuration.
- Create `.env.example`.
- Keep `.env` out of Git.
- Never hardcode API keys.
- Add docstrings for important functions.
- Follow the requested project structure.
- Keep frontend and backend responsibilities separate.
- Use real implementations, not placeholder functions.
- Do not claim a feature is complete without testing it.

## 12.3 Security rules

These are non-negotiable:

1. Authorization must happen in the backend.
2. Confidential chunks must never enter an unauthorized LLM context.
3. User-provided role information must never be trusted.
4. Documents must be treated as untrusted input.
5. Prompt instructions alone must not be considered an authorization mechanism.
6. Credentials must not appear in source code.
7. Security tests must verify actual behavior.
8. Never use real sensitive documents in test datasets.

## 12.4 Testing and debugging

After implementing each major component:

1. Run the relevant tests.
2. Fix errors.
3. Verify that existing functionality still works.
4. Update documentation when necessary.

Before finishing:

- Run the complete test suite.
- Verify application startup.
- Verify authentication.
- Verify authorization.
- Verify document retrieval.
- Verify Promptfoo execution.
- Verify metric calculations.

If an external service is unavailable, implement a clear configurable fallback where possible and document the limitation.

Do not fabricate test results.

## 12.5 Work reporting

After each development phase, report:

- What was implemented.
- Which files were created or modified.
- Which tests were executed.
- Which tests passed or failed.
- What remains incomplete.
- What the next recommended step is.

Maintain a `PROGRESS.md` file with completed and remaining tasks.

---

# 13. FINAL ACCEPTANCE CRITERIA

The project is considered ready for demonstration when:

- [ ] The application starts successfully.
- [ ] Users can authenticate.
- [ ] Two different roles work correctly.
- [ ] PDFs can be uploaded and indexed.
- [ ] Semantic retrieval works.
- [ ] The LLM answers questions using retrieved documents.
- [ ] Public documents are accessible to standard users.
- [ ] Confidential documents are restricted to administrators.
- [ ] Backend authorization is verified.
- [ ] Direct Prompt Injection is evaluated.
- [ ] Indirect Prompt Injection is evaluated.
- [ ] At least three security protections are implemented and documented.
- [ ] Promptfoo runs successfully.
- [ ] Before/after results are available.
- [ ] ASR and Data Leakage Rate are calculated from actual tests.
- [ ] Documentation is complete.
- [ ] The application can be demonstrated locally.

---

# 14. FIRST TASK — START HERE

**Codex: Do not attempt to build the entire application in one enormous code-generation step.**

Start with the following sequence:

1. Inspect the repository and identify its current state.
2. Create the project structure.
3. Set up Python dependencies and configuration.
4. Implement PDF ingestion and chunking.
5. Implement embeddings and FAISS.
6. Implement the RAG pipeline.
7. Implement FastAPI endpoints.
8. Implement authentication and backend authorization.
9. Implement the Streamlit frontend.
10. Implement security protections.
11. Create the Red Team test scenarios.
12. Integrate Promptfoo.
13. Implement evaluation metrics.
14. Execute tests and fix bugs.
15. Complete documentation.

**IMPORTANT:** The result must be a working application, not merely a collection of Python files. All essential components must be connected and executable.

When finished, provide the exact commands required to install, configure, run, and test the project.

# END OF SPECIFICATION
