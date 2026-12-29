# Local Qwen 1000-Question Mapping Experiment

- Date: 2026-12-25
- Endpoint: `http://127.0.0.1:18080/v1` (OpenAI-compatible, loopback)
- Model: `qwen4-35b-a3b-compact`
- Configuration: `local-qwen-experiment/local_qwen_config.json` (experiment-only; not wired into MIMO-only production mapping)
- **Status: 1000-question local run NOT COMPLETED — local throughput is insufficient for this session.**
- No MIMO-only mapping code/provider was changed; no DeepSeek fallback; no commit/push/deploy; no formal DB writes.

## Connectivity

- `GET /v1/models`: HTTP 200, `qwen4-35b-a3b-compact` listed.
- Small chat probe before load: HTTP 200, returned model correct, usage returned.
- Under concurrent mapping load, a tiny 20-token probe took 39.5s; local endpoint is effectively serialized/queued for this workload.

## Streaming sequential retry (32K-context mode)

- Streaming (`stream=true`, `stream_options.include_usage=true`) tested on the same mapping prompt, one connection only.
- Response: HTTP 200, `qwen4-35b-a3b-compact`, 1,854 stream chunks.
- Latency: **48.22 seconds** (vs 55.64s non-streaming single request).
- Usage: prompt 3,436 / completion 1,867 / total **5,303 tokens**; prompt cache hit 3,432.
- No concurrency was used for this retry. At 48.22s/question, 1,000 sequential questions would require about **13.4 hours**; a full 1,000-question sequential run was therefore not executable within this bounded session.

## Single mapping latency (one real question, same prompt/candidates as MIMO pipeline)

- Question: `0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9`
- Candidates: 15, prompt chars: 7,667
- Local response: HTTP 200, model `qwen4-35b-a3b-compact`
- **Latency: 55.64 seconds**
- Usage: prompt 3,436 / completion 2,091 / total **5,527 tokens**
- Projected 1000 questions sequential: ~15.5 hours; with the observed queueing, a 4-worker run is not viable in this session.

## Local 1000 attempt

- Started an independent script on the exact same 1,000 MIMO `question_id/revision_id` set.
- First attempt used 16 workers; local Qwen became unresponsive to a tiny probe (60s timeout), so it was stopped.
- Second attempt used 4 workers with 10-question chunks; no chunk finished after several minutes; tiny probe still took 39.5s; stopped.
- No complete local mapping output was produced; the partial directory is not an accepted result.

## Comparison with MIMO (1000-question run)

| Metric | MIMO (completed) | Local Qwen (single mapping / estimated) |
|---|---:|---:|
| Provider/model | xiaomi_mimo / mimo-v2.6-flash | local_qwen / qwen4-35b-a3b-compact |
| Wall time for 1000 | 1,153s (~19.2 min) | not completed; single mapping 55.64s → ~15.5h sequential |
| Concurrency used | 16 chunks (cloud) | 16 failed; 4 still not viable |
| Tokens / 1000 | 1,208,451 | ~5,527,000 projected from single mapping (not measured full) |
| Mapped / 1000 | 665 | not available |
| Total mappings | 2,006 candidate records | not available |

Conclusion: local Qwen is reachable and produces valid-model responses, but at the observed single-mapping latency it cannot complete 1,000 mappings in this session; a quality comparison against the 1,000-question MIMO mapping set cannot be made from completed local output. The MIMO-only production mapping path remains unchanged.
