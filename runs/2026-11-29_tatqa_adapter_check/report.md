# TAT-QA adapter: gold self-check against the frozen grader (zero API calls)

Each in-scope gold is rendered as a model answer and graded by the frozen v3.2 evaluator; acceptance is value, unit and period (the `answer` grader, no evidence check). `expected` is blank for diagnostics of grader conventions.

| Scope | Rows |
|---|---:|
| numeric | 1,018 |
| year_span | 63 |
| text_span | 370 |
| multi_span | 217 |

| Check | n | accepted | not as expected |
|---|---:|---:|---:|
| numeric:gold_text | 1,018 | 1,018 | 0 |
| numeric:gold_structured | 1,018 | 1,018 | 0 |
| numeric:gold_with_scale_word | 1,018 | 1,018 | 0 |
| numeric:wrong_7pct_plus_1 | 1,018 | 14 | 14 |
| numeric:base_units | 535 | 4 | 0 |
| year_span:gold_text | 63 | 63 | 0 |
| year_span:neighbour_year | 63 | 63 | 0 |
| numeric:percent_sign_dropped | 288 | 11 | 0 |

Grader conventions these checks expose (frozen v3.2, shared with FinQA):

- Percent golds below 100% accept any answer within 0.5 percentage points: values are compared on the ratio scale with an absolute floor of 0.005. For the 22 in-scope golds below 1 point that is a relative error above 50%; this is what `wrong_7pct_plus_1` catches.
- `base_units`: a correct value restated in base units (1,496,500,000 for 1,496.5 million) is rejected; the grader expects the number in the table's units, as on FinQA.
- `percent_sign_dropped`: a percent answer with neither a % sign nor unit=percent fails the unit check.
- `year_span:neighbour_year`: the 1% relative tolerance accepts the neighbouring year, which is why year-valued spans are out of scope.
