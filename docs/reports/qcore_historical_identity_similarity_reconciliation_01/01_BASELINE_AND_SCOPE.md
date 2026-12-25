# Baseline and scope

- Candidate groups: 4019
- Group size distribution: {2: 3792, 3: 192, 4: 34, 5: 1}
- Candidate member rows: 8301
- Unique candidate questions: 8175
- Questions shared across candidate groups: 126
- Pairwise rows: 4519
- Pairwise classification: {'SAME_QUESTION': 3586, 'UNRESOLVED': 933}
- Candidate groups are not assumed to be disjoint: 8,301 member rows reduce to 8,175 unique Questions; 126 membership appearances are shared across groups.
- Source: production QCore read-only, candidate CSV and existing source packages.

4,019 is candidate group count, not confirmed same-question count. SAME_QUESTION requires canonical fingerprint equality and source package presence; missing source artifacts are UNRESOLVED rather than silently accepted.
