# Skill-selection eval

Model `sonnet`, 2 trial(s) per prompt, listing order shuffled per trial.
Library: 68 public skills; ROUTR adds 29 `routr-*` skills.

| Subset | Without ROUTR | With ROUTR |
|---|---|---|
| All prompts | 44% (44/100) | 93% (93/100) |
| Right child skill is installed | 56% (44/78) | 91% (71/78) |
| Right child skill is NOT installed | 0% (0/22) | 100% (22/22) |
| Boundary pairs (debug vs ship, qa vs test…) | 44% (16/36) | 94% (34/36) |
| Held-out prompts | 46% (22/48) | 96% (46/48) |
| Picked a skill the prompt rules out | 4/100 | 0/100 |

A pick is correct if it is the expected router or a child skill the registry maps to it, so the
baseline gets credit for choosing the right child directly. Reproduce with
`python evals/selection/run.py run`. Method and caveats: [README.md](README.md).
