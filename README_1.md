# Simulation of an Urban Taxi System: Turin

A discrete-event simulator, written in Python, of a taxi service in a city modelled on Turin. It asks how many taxis the city needs, how much demand the fleet can take before it collapses, and whether moving idle taxis around during the day helps.

Project for the *Computer-Aided Simulations* course (Labs 2, 3 and 4), Politecnico di Torino.
**Author:** Kiyana Mirbaghestan (S359023) · **Full report:** [project.pdf](project.pdf)

![Map of the modelled area with the 80 taxi stands](turin_map.png)

## Main results

- **Fleet size has a sharp knee between 400 and 600 taxis.** With 400 taxis, 42.7% of calls are lost. With 600, none are. Beyond that, extra taxis barely shorten the wait.
- **The simulator agrees with theory.** At 1450 taxis the measured utilisation is 24.7%, against 24.8% predicted analytically.
- **Overload is sudden.** With 1450 taxis the wait stays below 4.5 min up to 50 users/min, then jumps to 12.7 min at 60 users/min, with 27.4% of calls lost.
- **Idle taxis drift downtown in the morning**, from 24% to 98% of the idle fleet, because taxis park where trips end.
- **Rebalancing helps a little.** It cuts the mean wait from 7.05 to 6.70 min for about one percentage point more empty driving, but it does not reduce unserved requests.

## Quick start

You need Python 3.8 or newer and matplotlib. Everything else is in the standard library.

```bash
pip install matplotlib

python Lab2.py              # a few seconds
python Lab3.py              # about 1 minute
python Lab3_dynamic.py      # about 30 seconds
python lab4_transient.py    # about 20 seconds
```

Each script runs on its own and can be run in any order. Results are printed in the terminal and figures are saved as PNG files in the current folder. Each figure also opens in a window: **close it to let the script continue**. To skip the windows on Linux or macOS, set the backend first:

```bash
MPLBACKEND=Agg python Lab3.py
```

All random seeds are fixed, so the printed numbers match the report.

## Files

| File | Lab | What it does | Figure saved |
|---|---|---|---|
| `Lab2.py` | 2 | Builds the city and the 80 stands, and computes the values the simulator should reproduce | `turin_map.png`, `turin_model_stats.png` |
| `Lab3.py` | 3 | Simulates constant demand; sweeps fleet size and arrival rate | `turin_experiments.png` |
| `Lab3_dynamic.py` | 3 | Simulates a 24-hour demand profile, with and without rebalancing | `turin_dynamic.png` |
| `lab4_transient.py` | 4 | Output analysis: warm-up detection and confidence intervals | `turin_transient.png` |
| `project.pdf` | 2–4 | Full report: assumptions, method and discussion | – |

## The model

- **City:** a 10 × 8 km rectangle. Distances use the Manhattan metric, which suits Turin's street grid.
- **Stands:** 80 in total. Twelve are at the approximate positions of real stands; the other 68 are generated around the centre with a fixed seed.
- **Users:** arrive as a Poisson process. 40% prefer to walk to a stand, but only do so if one is within 800 m. Everyone else calls a taxi.
- **Dispatch:** a caller gets a taxi from the nearest stand that has one. If no taxi is idle anywhere, the request is lost.
- **After a trip:** the taxi drives to the nearest stand with a free slot, which is reserved as soon as it sets off.

### Baseline parameters

| Parameter | Value |
|---|---|
| Fleet size | 1450 taxis (650 in `Lab3_dynamic.py`) |
| Arrival rate | 20 users/min (3 to 30 over the day in `Lab3_dynamic.py`) |
| Taxi speed | 20 km/h |
| Walking speed | 5 km/h |
| Stand capacity | 394 slots, multiplied by 5 in the simulators (1970) |
| Run length | 1200 min, the first 200 discarded as warm-up |

The parameters are constants at the top of each script. The dynamic script simulates one full day (1440 min) without a warm-up, and `lab4_transient.py` uses 2000 min runs.

### Events

The simulator keeps a future event set in a priority queue (`heapq`) and always jumps to the next event.

| Event | What happens |
|---|---|
| `user_arrival` | A user appears and either walks to a stand or calls a taxi |
| `reach_stand` | A walking user reaches the stand and takes a taxi, or calls one if it is empty |
| `pickup` | The taxi reaches the user and the trip starts |
| `dropoff` | The trip ends and the taxi heads for a stand |
| `park` | The taxi is parked and available again |

`Lab3_dynamic.py` replaces `user_arrival` with `candidate`, which generates time-varying arrivals by thinning. It also adds `rebalance` and `monitor`, both every 15 minutes.

## Results in detail

Sweep results are means over 5 independent runs. Error bars in the figures are 95% confidence intervals.

### Constant demand (`Lab3.py`)

Fleet size, at 20 users/min:

| Taxis | Mean wait [min] | Lost calls [%] | Utilisation [%] |
|---:|---:|---:|---:|
| 400 | 14.14 | 42.67 | 51.8 |
| 600 | 4.76 | 0.00 | 59.3 |
| 800 | 4.24 | 0.00 | 44.8 |
| 1000 | 4.10 | 0.00 | 35.7 |
| 1200 | 4.06 | 0.00 | 29.9 |
| **1450** | **4.02** | **0.00** | **24.7** |
| 1800 | 3.99 | 0.00 | 19.9 |

The knee is where Little's law puts it: 20 users/min × 24.4 min per request ≈ 489 busy taxis. The remaining 4 minutes are the drive from the nearest stand, so adding taxis cannot remove them.

![Constant demand: waiting time, lost calls and utilisation](turin_experiments.png)

### Demand over a day (`Lab3_dynamic.py`)

| Max moves per 15 min | Mean wait [min] | Unserved [%] | Empty km [%] |
|---:|---:|---:|---:|
| 0 (no rebalancing) | 7.05 | 6.35 | 34.7 |
| 25 | 6.83 | 6.41 | 35.5 |
| 50 | 6.71 | 6.35 | 35.7 |
| 100 | 6.70 | 6.40 | 35.7 |
| 200 | 6.70 | 6.40 | 35.7 |

Rebalancing works mainly between the two peaks. During the peaks almost every taxi is busy, so there is nothing left to move.

![Demand over a day, with and without rebalancing](turin_dynamic.png)

### Output analysis (`lab4_transient.py`)

- **Warm-up:** MSER-5 cuts the run at 5 min when the fleet starts spread over the stands, and at 38 min when it all starts downtown. The 200 min used in `Lab3.py` is therefore conservative.
- **Confidence intervals for the mean wait:** 3.95 ± 0.02 min from 10 independent runs, and 3.97 ± 0.05 min from batch means on one long run (20 batches). The two methods agree.

![Warm-up detection and confidence intervals](turin_transient.png)

## Limitations

- In the constant-demand model, trips start and end uniformly over the whole area, hills included.
- Taxi speed is constant: there is no traffic model.
- Users who find no taxi are lost instead of queueing, so waiting times are optimistic.
- Taxis driving back to a stand cannot be dispatched until they park.
- The arrival rates are estimates, not calibrated on real trip data.

The results describe a taxi system of Turin's size rather than Turin itself. The [report](project.pdf) discusses these choices and possible extensions.
