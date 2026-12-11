# AI Use Statement

I used Claude (Anthropic) as a coding assistant. It wrote most of the Python code (pandas, matplotlib, SciPy, python-pptx) that loads the EPA AirData files, labels each unhealthy day by its likely cause, runs the statistical tests, and builds the charts and slides. It also helped choose the research question and edit the slide text.

I checked the results three ways:

1. **Against real fires:** the worst smoke days in the data match CAL FIRE dates for the Camp Fire (Nov 2018), the SCU/LNU fires (Aug–Sep 2020) and the Tubbs Fire (Oct 2017).
2. **By reading raw rows:** this caught late-November wood-burning days and July 4 fireworks that had been wrongly labeled as smoke, so the labeling rules were fixed.
3. **By re-running everything from the raw EPA files:** every number on the slides matches the output in `results.txt`.

All code and data are public in this repository.
