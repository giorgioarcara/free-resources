# Migration notes: Google Doc → resources.yml

Source: the Google Doc "Free education resources for research in Neuroscience and Neurorehabilitation"
(last updated 10/05/2025). Migrated on 2026-12-11.
Result: **90 resources** in `resources.yml`. All of them passed the link checker on 2026-12-11, except
Freepik and PNGWing, which block automated requests and must be checked by hand.

## Please review

- **Analyzing EEG data course (Giorgio Arcara)**: language set to *English*. Change it to *Italian* if
  the videos and slides are in Italian.
- **PNGWing**: images on aggregator sites often have unclear licensing. Consider removing it.
- **"A guide to abstract mathematics (CMU course book)"**: I could not identify the exact title or
  author of `bws_book.pdf`, so the title is generic. Fix it if you know the book.
- **Learn JavaScript** may be mostly paid; it is tagged `Partly paid`.
- **mltut.com lists** (statistics, machine learning) are pages full of affiliate links. Keep them or
  drop them, as you prefer.
- **Ten simple (empirical) rules for writing science**: your personal remark ("I believe (GA) the
  analysis could be biased…") became a neutral note with a link to the PubPeer comment.
- **Deep Learning (Goodfellow et al.)**: "with an emphasis on practice" was dropped from the
  description, since the book is mostly theoretical.

## Left out

These items are also recorded in [`removed_resources.yml`](removed_resources.yml), the permanent archive
of removed resources. The unofficial PDFs and the Drive copies are recorded without their URL.

| Item | Reason |
|---|---|
| All "inner link" Google Drive copies (Strang Calculus, abstract mathematics guide, Mooculus book, Diffy Qs, Mathematics for Computer Science) | Personal copies of other people's PDFs. The official links are kept. |
| Mike X Cohen, *Linear Algebra* PDF (agorism.dev) | Unofficial copy of a commercial book. The R code companion by A. Pastukhov is kept instead. |
| Hulley et al., *Designing Clinical Research* PDF (ndl.ethernet.edu.et) | Unofficial copy of a commercial book. |
| *Data clustering* PDF (haralick.org) | The PDF is a © 2014 CRC Press / Taylor & Francis book, so it is an unofficial copy. |
| Daniel, *Biostatistics: A Foundation…*; van Belle et al., *Biostatistics: A Methodology…*; *Medical Statistics Made Easy*; Dalgaard, *Introductory Statistics with R* | No link in the Doc. These are commercial books with no official free version. |
| Caliskan & Verlato, *Medical Statistics with R* | No link in the Doc. I found no official open book, only scattered lecture slides on univr.it. |
| Brady Neal YouTube playlist | Merged into the course page, which already links the videos. |
| Duplicates: R for Data Science (listed twice), pLoT course (two links) | Merged. |

## URLs changed

| Resource | Old | New | Why |
|---|---|---|---|
| Hernán & Robins, *What If* | hsph.harvard.edu/…/hernanrobins_WhatIf_26apr24.pdf | miguelhernan.org/whatifbook | Official page, always the latest version |
| Introductory Statistics (OpenStax), was "Open Statistic Book" | cloudfront PDF with `utm_source=chatgpt.com` | openstax.org/details/books/introductory-statistics-2e | Official page; tracking parameter removed |
| Hefferon, *Linear Algebra* | cs.ox.ac.uk/files/12921/book.pdf | hefferon.net/linearalgebra/ | Author's official page |
| R for Data Science | r4ds.had.co.nz (1st ed.) | r4ds.hadley.nz (2nd ed.) | Current edition |
| An Introduction to Statistical Learning | old 7th-printing PDF | statlearning.com | Official site, with R and Python editions |
| The Elements of Statistical Learning | ESLII.pdf | hastie.su.domains/ElemStatLearn/ | Official landing page |
| An Introduction to Graph Theory | arxiv.org/pdf/2308.04512 | arxiv.org/abs/2308.04512 | Abstract page instead of the PDF |
| Discrete Mathematics (Levin) | …/pdfs/dmoi4.pdf | discrete.openmathbooks.org | Landing page; the PDF name changes with each edition |
| The Turing Way | GitHub repository | book.the-turing-way.org | The readable book |
| Mathematical Foundations of Data Sciences | GitHub `book.md` | mathematical-tours.github.io/book/ | Rendered page (Quarto treats `.md` links as local files) |
| Research Methodology and Scientific Writing | Springer link with `fbclid=…` | same link without tracking | Tracking parameter removed |
| EEG data analysis lecturelets | …`&ab_channel=MikeXCohen` | parameter removed | Tidier URL |
| Neurohackademy lectures | /course_type/lectures/ | neurohackademy.org/archive/ | Old page returns 404 |
| Calculus (Strang) | ocw.mit.edu/resources/res-18-001-…-spring-2005/textbook/ | ocw.mit.edu/courses/res-18-001-calculus-fall-2023/ | Old page returns 404 |
| Mooculus | mooculus.osu.edu | ximera.osu.edu/mooculus | Redirects there |
| Probabilistic Language of Thought | thelogicalgrammar.github.io/pLoT_course/ | faustocarcassi.com/pLoT_course/intro.html | Redirects there |
| Introduction to Data Science (Irizarry) | rafalab.github.io/dsbook/ | rafalab.dfci.harvard.edu/dsbook-part-1/ (part 2 linked in the description) | New two-volume edition |
| Probability and Statistics for Data Science | cims.nyu.edu/… | courant.nyu.edu/… | Redirects there |
| Scientific writing advice (Dumoulin group wiki), was "Suggestions for Scientific Writing" | dlwiki.nin.nl/Writing_and_publishing | dlwiki.spinozacentre.nl/Writing_and_publishing | The wiki moved |
| PNGWing | a specific download page | pngwing.com | Homepage |

## Split into separate entries

- **Analyzing EEG data course**: video lectures, slides and code (3 entries).
- **R online books (Wickham)**: R for Data Science (deduplicated) and Advanced R.
- **Mixed effects models in R (Bodo Winter)**: tutorial 1 and tutorial 2.
- **2023 free tutorials (PythonSpace)**: Python Tutorial, Learn JavaScript, SQLBolt, Git tutorials
  (Atlassian), W3Schools, CSS-Tricks.
- **Free MOOCs on computational reproducibility**: Reproducible Research I and II.
- **Free images**: Freepik and PNGWing.

## Vague titles renamed

- "Psychometrics free books" → *An introduction to psychometric theory with applications in R* (Revelle)
- "Causal Inference book" → *Handbook of Regression Modeling in People Analytics (causal inference chapter)*
- "Causal inference" (Kurz blog) → *Causal inference: boost your power with baseline covariates*
- "Free book on causal inference" → *Causal Inference: What If*
- "Learning statistics with simulations in R" → *Learning Statistical Models Through Simulation in R* (Barr)
- "Mathematics for Machine Learning - 1 / - 2" → *Mathematics for Machine Learning* (Deisenroth et al.) and
  *Mathematics for Machine Learning (lecture notes)* (Garrett Thomas)
- "MIT CSAILS 800 classes" → *Computer science courses with video lectures*
- "An online course on statistics and psychometrics" → *Psychology and Human Factors in R II (PSY5220)*
- "Item Response Theory" → *An introduction to Item Response Theory models with R* (Epifania)
- "Data Science Book" → *Introduction to Data Science* (Irizarry)
- "Python and R" → *Another Book on Data Science*
- "Cheatsheet for correspondence between common statistical tests and Linear models" →
  *Common statistical tests are linear models (cheat sheet)*
- "Ten simple rules for writing in science" → *Ten simple (empirical) rules for writing science* (actual title)
