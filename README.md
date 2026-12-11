# Improving Parking Efficiency and Reducing Visitor Waiting Time at MEGA Shopping Malls in Kazakhstan: A Data Analytics Study

**DA Project 2 - Task 2 (B2B bottleneck case)** · Author: Marat Yerassyl (SDU) · December 2026
Company: **MEGA shopping malls** (Mega Center Management / Astana Group) - MEGA Alma-Ata and MEGA Park (Almaty), MEGA Silk Way (Astana)

> **Simulated data.** MEGA does not publish hourly parking data, so this repository uses a **simulated** parking observation log whose scale is anchored to public figures (capacities, visits, visit length, parking revenue, official holiday calendar, sale dates). **No row is an actual MEGA record.** All assumptions are listed in `simulate_data.py`, `data_note.pdf` and Section 7 of the notebook.

## Start here

| File | What it is |
|---|---|
| [`memo.pdf`](memo.pdf) | **1-page memo**: Problem -> Bottleneck -> H1 -> H0 -> Result -> Advice |
| [`data_note.pdf`](data_note.pdf) | **1-page data note**: sources, real vs simulated parts, columns, what is missing, what the data must not be used for |
| [`analysis.ipynb`](analysis.ipynb) | Full analysis: evidence, process map, hypotheses, cleaning, data dictionary, EDA, charts, t-test, chi-square, recommendations, limitations |
| [`data_raw.csv`](data_raw.csv) | Raw (simulated) log before cleaning - 2,256 rows x 15 columns, with realistic recording errors |
| [`data_clean.csv`](data_clean.csv) | Clean data set - **2,190 rows x 24 columns** |
| [`simulate_data.py`](simulate_data.py) | Generator of `data_raw.csv` (random seed 2025); every parameter tagged REAL / DERIVED / ASSUMPTION |
| `data_dictionary.csv` | Meaning, type, unit, allowed range and missing-value code for every column |
| `results.json` | All test statistics as computed by the notebook (memo numbers come from here) |
| `figures/` | Charts produced by the notebook |

## Problem -> bottleneck -> hypotheses -> result

* **Problem:** record demand (47 mln visits in 2025, +10%) meets a fixed number of spaces (1,740 at MEGA Alma-Ata, 1,119 at MEGA Park). Parking revenue of the Almaty malls rose 37% in one year (877 mln -> 1.2 bn KZT, 2022-23), MEGA is rebuilding parking and entrances, and the Astana road authority warned about load on MEGA Silk Way's car-park entry.
* **Bottleneck:** the **entry barrier when free spaces run out** - a car can only enter when another leaves.

![Process map](figures/fig1_process_map.png)

| | H1 - peak hours | H2 - special event days |
|---|---|---|
| H0 | Mean entry wait is the same in peak and non-peak hours | High occupancy (>= 85%) is independent of event days |
| Test | Welch t-test, one-sided | Chi-square test of independence |
| Result | 2.05 vs 0.99 min (+1.06 min), t = 7.52, p = 5.3e-14 | 32.8% vs 7.6% of hours at 85%+, chi2 = 120.35, p = 5.3e-28 |
| Decision (alpha = 0.05) | **H0 rejected** | **H0 rejected** |

![Bottleneck curve](figures/fig4_bottleneck_curve.png)

**Advice:** (1) peak-window entry management, (2) event-day parking plan, (3) live free-space information per level (pilot first), (4) measure real waits from barrier data before investing in capacity. These results describe the simulated system; MEGA's real barrier data are needed to confirm them.

## Public sources (accessed 11.12.2026)

1. Kapital.kz, 20.02.2026 - [MEGA MeetUp'26: 20 лет, изменившие рынок ретейла Казахстана](https://kapital.kz/business/145181/mega-meetup26-20-let-izmenivshie-rynok-retejla-kazahstana.html) - 47 mln visits in 2025 (+10%), 300+ events, average visit 112 min.
2. BES.media, 16.07.2024 - [ТРЦ Mega Смагулова в Алматы заработали 1,2 млрд тенге доходов от паркинга в 2023 году](https://bes.media/news/trts-mega-smagulova-v-almati-zarabotali-12-mlrd-tenge-dohodov-ot-parkinga-v-2023-godu/) - parking revenue, 1,740 / 1,119 spaces.
3. Finratings.kz, 20.07.2026 - [Как парковка в MEGA Silkway обошлась почти в 11 тысяч тенге](https://finratings.kz/news/15582-kak-parkovka-v-mega-silkway-oboshlas-pochti-v-11-tysiach-tenge/) - football broadcast night with especially many cars; tariff increases.
4. WEproject, 04.03.2017 (Astana Dept. of Motor Roads) - [Порядок движения близ Mega Silk Way во время технического открытия будет изменен](https://weproject.media/articles/detail/poryadok-dvizheniya-bliz-mega-silk-way-vo-vremya-tekhnicheskogo-otkrytiya-budet-izmenen/?amp=y) - 30k/45k visitors, 440 + 1,700 spaces, risk of load on entry/exit.
5. BES.media, 10.09.2026 (partner material) - [Mega Alma-Ata завершает модернизацию почти на 21 млрд тенге](https://bes.media/news/mega-alma-ata-zavershaet-modernizatsiyu-pochti-na-21-mlrd-tenge/) - parking reconstruction, new entrance/exit.
6. Forbes.kz, 25.04.2025 - [MEGA MeetUP'25: стратегический диалог девелопера и арендаторов](https://forbes.kz/articles/mega-meetup25-strategicheskiy-dialog-developera-i-arendatorov-da4180) - 43 mln+ visits in 2024.
7. Kapital.kz, 24.03.2017 - [Более 500 тысяч человек побывало в ТРЦ MEGA в минувшие выходные](https://kapital.kz/business/58458/boleye-500-tysyach-chelovek-pobyvalo-v-trts-mega-v-minuvshiye-vykhodnyye.html) - holiday traffic record.
8. BES.media, 26.11.2025 - [Гид по Чёрной пятнице: лучшие скидки Dostyk Plaza, Mega, Хан Шатыра и Керуена](https://bes.media/news/gid-po-chyornoy-pyatnitse-luchshie-skidki-dostyk-plaza-mega-han-shatir-i-keruen/) - MEGA sale 1-29 Nov 2025.
9. BCC Journal - [Производственный календарь в Казахстане на 2025 год](https://www.bcc.kz/cn/bcc-journal/work-schedule-calendar-2025/); gov.kz, 21.11.2024 - [Казахстанцы отдохнут с 1 по 4 января 2025 года](https://www.gov.kz/memleket/entities/enbek/press/news/details/887881?lang=ru) - 2025 days off.
10. Millard-Ball, Weinberger & Hampshire (2014) - [Is the Curb 80% Full or 20% Empty?](https://millardball.its.ucla.edu/wp-content/uploads/sites/22/2022/06/Millard-Ball_Weinberger_Hampshire_2014_Assessing_the_impacts_SFPark.pdf); Fulman & Benenson - [arXiv 1610.08890](https://arxiv.org/pdf/1610.08890) - 85% occupancy rule.
11. Bizmedia.kz, 05.07.2026 - [В MEGA Alma-Ata временно закроют часть бутиков и парковку](https://bizmedia.kz/2026-07-05-v-mega-alma-ata-vremenno-zakroyut-chast-butikov-i-parkovku/) - temporary parking closure.

## How to reproduce

```bash
pip install -r requirements.txt
python simulate_data.py          # optional: re-creates data_raw.csv (seed 2025)
jupyter notebook analysis.ipynb  # Kernel -> Restart & Run All
```
The notebook checks that `data_raw.csv` is reproduced exactly by the generator, rebuilds `data_clean.csv`, `data_dictionary.csv`, `results.json` and `figures/`, and ends with an automatic check of the brief's dataset requirements.
