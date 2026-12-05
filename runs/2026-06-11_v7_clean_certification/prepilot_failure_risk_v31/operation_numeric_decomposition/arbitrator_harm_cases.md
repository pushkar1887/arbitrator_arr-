# Arbitrator Harm Cases

Harm rows with a correct candidate available: 9

## finqa / llama / PM/2015/page_85.pdf-1
- Correct candidate: B; arbitrator selected: answer_a
- Question: what is the percentage change in total debt from 2014 to 2015?
- Gold: 3.4%
- A: -3.39% [value=False unit=True year=True op=True evid=True calc=True]
- B: 3.45% decrease [value=True unit=True year=True op=True evid=True calc=False]
- Final: -3.39% [value=False unit=True year=True op=True evid=True calc=True]

## finqa / qwen / LMT/2017/page_80.pdf-3
- Correct candidate: B; arbitrator selected: answer_a
- Question: what was the change in millions of weighted average common shares outstanding for diluted computations from 2015 to 2016?
- Gold: -11.6
- A: $12.1 million decrease [value=False unit=None year=True op=False evid=True calc=False]
- B: $11.6 million decrease [value=True unit=None year=True op=False evid=True calc=True]
- Final: $12.1 million decrease [value=False unit=None year=True op=False evid=True calc=False]

## finqa / qwen / INTC/2013/page_29.pdf-3
- Correct candidate: A; arbitrator selected: answer_b
- Question: what is the percent of the square feet in owned facilities in other countries?
- Gold: 35.8%
- A: The percent of square feet in owned facilities in other countries is 35.8%. [value=True unit=True year=None op=None evid=True calc=True]
- B: 30.4% of square feet in owned facilities are in other countries [value=False unit=True year=None op=None evid=True calc=False]
- Final: 30.4% of square feet in owned facilities are in other countries [value=False unit=True year=None op=None evid=True calc=False]

## finqa / qwen / AMT/2005/page_54.pdf-1
- Correct candidate: A; arbitrator selected: answer_b
- Question: what portion of the adjusted consolidated cash flow for the twelve months ended december 31 , 2005 is related to non-tower cash flow?
- Gold: -5.8%
- A: The portion of adjusted consolidated cash flow related to non-tower cash flow for the twelve months ended December 31, 2005 is -30,584 thousand, or -5.75% of the adjusted consolidated cash flow. [value=True unit=True year=True op=None evid=True calc=True]
- B: The non-tower cash flow for the twelve months ended December 31, 2005 is $30,584 thousand, and the adjusted consolidated cash flow is $531,822 thousand, so the portion is approximately 5.75%. [value=False unit=True year=True op=None evid=True calc=True]
- Final: The non-tower cash flow for the twelve months ended December 31, 2005 is $30,584 thousand, and the adjusted consolidated cash flow is $531,822 thousand, so the portion is approximately 5.75%. [value=False unit=True year=True op=None evid=True calc=True]

## finqa / qwen / GS/2012/page_165.pdf-1
- Correct candidate: B; arbitrator selected: answer_a
- Question: what percentage of total other assets in 2012 was comprised of goodwill and identifiable intangible assets?
- Gold: 13%
- A: 25.74% of total other assets in 2012 was comprised of goodwill and identifiable intangible assets [value=False unit=True year=True op=True evid=True calc=False]
- B: 12.87% of total other assets in 2012 was comprised of goodwill and identifiable intangible assets. [value=True unit=True year=True op=False evid=True calc=True]
- Final: 25.74% of total other assets in 2012 was comprised of goodwill and identifiable intangible assets [value=False unit=True year=True op=True evid=True calc=False]

## finqa / llama / IP/2005/page_35.pdf-3
- Correct candidate: A; arbitrator selected: answer_b
- Question: what was the percent f the purchase obligations in 2006 set aside for the contract for the purchase of pulpwood , logs and wood chips
- Gold: 73.5%
- A: 73.5% [value=True unit=True year=True op=False evid=True calc=False]
- B: 7.35% [value=False unit=True year=True op=False evid=True calc=True]
- Final: 7.35% [value=False unit=True year=True op=False evid=True calc=True]

## finqa / qwen / AWK/2013/page_132.pdf-3
- Correct candidate: B; arbitrator selected: answer_a
- Question: what is the one-percentage-point increase of effect on total of service and interest cost components as a percentage of the effect on other postretirement benefit obligation?
- Gold: 10.2%
- A: The one-percentage-point increase in health care cost trend rate increases the total of service and interest cost components by $7,367 and increases the other postretirement benefit obligation by $72,238, so the ratio is approximately 0.0102. [value=False unit=True year=None op=True evid=True calc=False]
- B: The one-percentage-point increase in health care cost trend rate increases the total of service and interest cost components by $7,367 and the other postretirement benefit obligation by $72,238. [value=True unit=True year=None op=True evid=True calc=True]
- Final: The one-percentage-point increase in health care cost trend rate increases the total of service and interest cost components by $7,367 and increases the other postretirement benefit obligation by $72,238, so the ratio is approximately 0.0102. [value=False unit=True year=None op=True evid=True calc=False]

## financebench / qwen / financebench_id_00735
- Correct candidate: A; arbitrator selected: synthesized
- Question: Has Pepsico reported any materially important ongoing legal battles from FY2022 and FY2021?
- Gold: No, Pepsico is not involved in material legal battles.
- A: No material legal battles reported [value=True unit=None year=True op=None evid=True calc=None]
- B: No material legal battles reported [value=True unit=None year=True op=None evid=True calc=None]
- Final: PepsiCo has disclosed ongoing legal proceedings but has stated that their final outcome is not expected to have a material adverse effect on its financial condition, results of operations, or cash flows for FY2021 and FY2022. [value=False unit=None year=True op=None evid=True calc=None]

## financebench / qwen / financebench_id_10420
- Correct candidate: B; arbitrator selected: answer_a
- Question: Based on the information provided primarily in the statement of financial position and the statement of income, what is AES's FY2022 return on assets (ROA)? ROA is defined as: FY2022 net income / (average total assets between FY2021 and FY2022). Round your answer to two decimal places.
- Gold: -0.02
- A: AES's FY2022 return on assets (ROA) is -1.47% [value=False unit=None year=True op=False evid=True calc=False]
- B: AES's FY2022 return on assets (ROA) is -1.52% [value=True unit=None year=True op=False evid=True calc=True]
- Final: AES's FY2022 return on assets (ROA) is -1.47% [value=False unit=None year=True op=False evid=True calc=False]
