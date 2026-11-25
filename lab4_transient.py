import heapq
import math
import random
import statistics
from collections import deque

import matplotlib.pyplot as plt



# 1. PARAMETERS      (time in minutes, distance in km)

CITY_W, CITY_H = 10.0, 8.0     # modelled area

N_TAXIS        = 1450          # real Turin fleet
LAMBDA         = 20.0          # users per minute
P_WALK_PREF    = 0.40          # fraction who WOULD RATHER walk to a stand
MAX_WALK_KM    = 0.8           # ... but only if one is within this distance,
                               # otherwise they give up and call instead

SPEED_TAXI     = 20.0          # km/h, average urban speed
SPEED_WALK     = 5.0           # km/h

CAPACITY_SCALE = 5             # multiplies the stand capacities of the map
                               # (so that the whole fleet can be parked)

SIM_TIME       = 1200.0        # length of one run [min]
WARMUP         = 200.0         # ignore statistics before this time
SEED           = 42

V_TAXI = SPEED_TAXI / 60.0     # km per minute
V_WALK = SPEED_WALK / 60.0


# 2. THE CITY
def manhattan(ax, ay, bx, by):
    # Distance along a street grid, not as the crow flies.
    return abs(ax - bx) + abs(ay - by)


def random_point():
    return random.uniform(0, CITY_W), random.uniform(0, CITY_H)


# Stand coordinates produced by Lab2.py -> (x, y, capacity)
STANDS_RAW = [
    (5.05, 3.75, 20),  # Porta Nuova
    (4.60, 4.60, 16),  # Porta Susa
    (5.30, 4.40, 12),  # Piazza Castello
    (4.45, 4.90, 10),  # Piazza Statuto
    (5.85, 4.35, 10),  # Piazza Vittorio
    (5.75, 2.95, 10),  # Molinette
    (5.25, 1.80, 10),  # Lingotto
    (5.55, 1.15, 8),   # Piazza Bengasi
    (4.60, 3.85, 8),   # Politecnico
    (4.05, 5.45, 8),   # Parco Dora
    (5.00, 6.55, 8),   # Piazza Rebaudengo
    (3.45, 1.55, 8),   # Mirafiori
    (4.71, 5.27, 6), (3.43, 3.89, 4), (2.03, 5.92, 3), (6.16, 5.25, 6),
    (1.99, 0.99, 3), (3.51, 3.41, 4), (6.19, 3.08, 4), (3.94, 7.56, 3),
    (6.26, 6.57, 4), (4.02, 2.89, 4), (6.40, 4.77, 6), (4.35, 2.48, 4),
    (4.21, 6.62, 4), (3.66, 4.77, 4), (6.01, 1.47, 4), (1.37, 3.69, 3),
    (5.00, 2.75, 4), (6.47, 6.10, 4), (4.34, 1.90, 4), (2.43, 4.75, 4),
    (3.07, 6.16, 4), (5.67, 5.13, 6), (2.22, 6.74, 3), (1.45, 3.10, 3),
    (2.71, 7.36, 3), (6.25, 4.01, 6), (3.53, 6.10, 4), (2.58, 4.04, 4),
    (5.18, 6.06, 4), (3.06, 4.76, 4), (4.15, 4.11, 6), (6.83, 7.13, 3),
    (1.97, 3.63, 3), (6.50, 1.46, 3), (5.53, 6.57, 4), (5.03, 7.21, 4),
    (5.45, 5.64, 6), (2.30, 1.43, 3), (3.51, 7.26, 3), (1.45, 6.97, 3),
    (0.84, 3.56, 3), (1.64, 2.24, 3), (1.47, 6.33, 3), (2.07, 3.16, 3),
    (3.49, 2.84, 4), (0.72, 4.92, 3), (3.98, 0.61, 3), (0.96, 2.64, 3),
    (5.75, 3.43, 6), (3.44, 5.61, 4), (2.54, 3.03, 4), (2.93, 1.74, 3),
    (4.58, 5.80, 4), (6.05, 2.47, 4), (1.60, 4.41, 3), (4.76, 1.61, 4),
    (4.85, 0.84, 3), (6.40, 0.95, 3), (6.40, 5.63, 4), (3.19, 2.25, 4),
    (3.34, 4.37, 4), (5.11, 4.89, 6), (4.97, 2.23, 4), (4.53, 6.30, 4),
    (3.05, 0.54, 3), (4.16, 5.99, 4), (4.68, 3.15, 6), (5.77, 7.46, 3),
]


class Stand:
    def __init__(self, x, y, capacity):
        self.x, self.y = x, y
        self.capacity = capacity
        self.parked = deque()      # taxis currently parked here (FIFO)
        self.incoming = 0          # slots reserved by taxis on their way

    def free_slots(self):
        return self.capacity - len(self.parked) - self.incoming


class Taxi:
    def __init__(self, taxi_id):
        self.id = taxi_id
        self.time_with_passenger = 0.0
        self.time_empty = 0.0
        self.km_with_passenger = 0.0
        self.km_empty = 0.0



# 3. THE SIMULATOR
class Simulation:

    def __init__(self, seed=SEED, n_taxis=N_TAXIS, lam=LAMBDA,
                 init_mode="spread"):
        random.seed(seed)
        self.lam = lam
        self.now = 0.0
        self.fes = []
        self._seq = 0

        self.stands = [Stand(x, y, c * CAPACITY_SCALE)
                       for (x, y, c) in STANDS_RAW]
        self.taxis = [Taxi(i) for i in range(n_taxis)]
        self._park_initial_fleet(init_mode)

        # statistics (only collected after the warm-up)
        self.wait_call = []        # dispatch waiting time, users who called
        self.wait_fallback = []    # dispatch wait, walkers who found no taxi
        self.walk_time = []        # walking time of users who walked
        self.n_call = self.n_call_lost = 0
        self.n_walk = self.n_walk_lost = self.n_fallback = 0

        # every waiting time with its timestamp, warm-up included,
        # used only to draw the transient plot
        self.wait_series = []

    # ---------------- setup ----------------
    def _park_initial_fleet(self, mode="spread"):
        
        #Place the fleet at time zero.

        #"spread"  the fleet is distributed over all the stands; this is
                  #close to the steady state, so the transient is short
                  # the whole fleet starts at the stands closest to the
                   #city centre; deliberately unrealistic, used to create
                  #a visible transient phase for Section 4
        
        if mode == "centre":
            order = sorted(self.stands,
                           key=lambda s: manhattan(s.x, s.y, 5.2, 4.3))
        else:
            order = self.stands

        i = 0
        for taxi in self.taxis:
            for _ in range(len(order)):
                stand = order[i % len(order)] if mode != "centre" else None
                if mode == "centre":
                    # fill the central stands first, overflowing outwards
                    stand = next((s for s in order if s.free_slots() > 0),
                                 order[-1])
                    stand.parked.append(taxi)
                    break
                i += 1
                if stand.free_slots() > 0:
                    stand.parked.append(taxi)
                    break

    # ---------------- engine ----------------
    def schedule(self, delay, kind, data=None):
        self._seq += 1
        heapq.heappush(self.fes, (self.now + delay, self._seq, kind, data))

    def run(self):
        self.schedule(random.expovariate(self.lam), "user_arrival")
        while self.fes:
            t, _, kind, data = heapq.heappop(self.fes)
            if t > SIM_TIME:
                break
            self.now = t
            getattr(self, kind)(data)
        return self.results()

    def recording(self):
        #True once the warm-up period is over.
        return self.now >= WARMUP

    # helpers 
    def nearest_stand_with_taxi(self, x, y):
        best, best_d = None, float("inf")
        for s in self.stands:
            if s.parked:
                d = manhattan(x, y, s.x, s.y)
                if d < best_d:
                    best, best_d = s, d
        return best, best_d

    def nearest_stand_any(self, x, y):
        best, best_d = None, float("inf")
        for s in self.stands:
            d = manhattan(x, y, s.x, s.y)
            if d < best_d:
                best, best_d = s, d
        return best, best_d

    def nearest_stand_with_space(self, x, y):
        best, best_d = None, float("inf")
        for s in self.stands:
            if s.free_slots() > 0:
                d = manhattan(x, y, s.x, s.y)
                if d < best_d:
                    best, best_d = s, d
        return best, best_d

    def start_trip(self, taxi, ox, oy):
        #The passenger is on board at (ox, oy). Drive to a destination.
        dx, dy = random_point()
        d = manhattan(ox, oy, dx, dy)
        t = d / V_TAXI
        taxi.time_with_passenger += t
        taxi.km_with_passenger += d
        self.schedule(t, "dropoff", (taxi, dx, dy))

    # events 
    def user_arrival(self, _):
        self.schedule(random.expovariate(self.lam), "user_arrival")
        ux, uy = random_point()

        # decide: walk to a stand, or call a taxi? 
        # A user only walks if (a) they prefer to AND (b) a stand is close.
        walks = False
        if random.random() < P_WALK_PREF:
            stand, d_walk = self.nearest_stand_any(ux, uy)
            if d_walk <= MAX_WALK_KM:
                walks = True

        if walks:
            # the user walks to the nearest stand 
            if self.recording():
                self.n_walk += 1
            self.schedule(d_walk / V_WALK, "reach_stand",
                          (stand, d_walk / V_WALK))
        else:
            # the user phones or uses the app 
            if self.recording():
                self.n_call += 1
            stand, d = self.nearest_stand_with_taxi(ux, uy)
            if stand is None:                       # no taxi anywhere
                if self.recording():
                    self.n_call_lost += 1
                return
            taxi = stand.parked.popleft()           # it leaves the stand
            t = d / V_TAXI
            taxi.time_empty += t
            taxi.km_empty += d
            self.schedule(t, "pickup", (taxi, ux, uy, self.now, "call"))

    def pickup(self, data):
        taxi, ux, uy, t_request, tag = data
        wait = self.now - t_request
        self.wait_series.append((self.now, wait))
        if self.recording():
            if tag == "call":
                self.wait_call.append(wait)
            else:
                self.wait_fallback.append(wait)
        self.start_trip(taxi, ux, uy)

    def reach_stand(self, data):
        stand, walked = data

        if stand.parked:                            # a taxi is waiting
            taxi = stand.parked.popleft()
            if self.recording():
                self.walk_time.append(walked)
            self.start_trip(taxi, stand.x, stand.y)
            return

        # the stand is empty: the user gives up walking and calls 
        if self.recording():
            self.n_fallback += 1
            self.walk_time.append(walked)

        other, d = self.nearest_stand_with_taxi(stand.x, stand.y)
        if other is None:                           # no taxi anywhere
            if self.recording():
                self.n_walk_lost += 1
            return

        taxi = other.parked.popleft()
        t = d / V_TAXI
        taxi.time_empty += t
        taxi.km_empty += d
        self.schedule(t, "pickup",
                      (taxi, stand.x, stand.y, self.now, "fallback"))

    def dropoff(self, data):
        taxi, x, y = data
        stand, d = self.nearest_stand_with_space(x, y)
        if stand is None:                           # should not happen
            stand, d = self.nearest_stand_any(x, y)
        stand.incoming += 1
        t = d / V_TAXI
        taxi.time_empty += t
        taxi.km_empty += d
        self.schedule(t, "park", (taxi, stand))

    def park(self, data):
        taxi, stand = data
        stand.incoming -= 1
        stand.parked.append(taxi)

    # ---------------- output ----------------
    def results(self):
        obs = SIM_TIME - WARMUP
        n = len(self.taxis)
        busy = sum(t.time_with_passenger for t in self.taxis)
        empty = sum(t.time_empty for t in self.taxis)
        km_p = sum(t.km_with_passenger for t in self.taxis)
        km_e = sum(t.km_empty for t in self.taxis)

        return {
            "wait_call":  sum(self.wait_call) / len(self.wait_call)
                          if self.wait_call else 0.0,
            "walk_time":  sum(self.walk_time) / len(self.walk_time)
                          if self.walk_time else 0.0,
            "loss_call":  100 * self.n_call_lost / self.n_call
                          if self.n_call else 0.0,
            "wait_fb":    sum(self.wait_fallback) / len(self.wait_fallback)
                          if self.wait_fallback else 0.0,
            "fallback":   100 * self.n_fallback / self.n_walk
                          if self.n_walk else 0.0,
            "loss_walk":  100 * self.n_walk_lost / self.n_walk
                          if self.n_walk else 0.0,
            "util":       100 * busy / (n * SIM_TIME),
            "occupancy":  100 * (busy + empty) / (n * SIM_TIME),
            "deadhead":   100 * km_e / (km_e + km_p) if km_e + km_p else 0.0,
            "n_call":     self.n_call,
            "n_walk":     self.n_walk,
            "obs_time":   obs,
        }



# 4. LAB 4 - AUTOMATIC TRANSIENT DETECTION


def welch_smooth(x, w=200):
    #Moving average of half-window w. Used only for plotting.
    out = []
    for i in range(len(x)):
        lo = max(0, i - w)
        hi = min(len(x), i + w + 1)
        out.append(sum(x[lo:hi]) / (hi - lo))
    return out


def mser5(x, batch=5, min_tail=10):
    """
    Automatic truncation point, MSER-5.

    Returns (cutoff_index, mser_curve).  Suffix sums make every candidate
    an O(1) update, so the whole scan is linear in the number of batches.
    """
    # 1. average the data in non-overlapping batches of 5
    b = [sum(x[i:i + batch]) / batch
         for i in range(0, len(x) - batch + 1, batch)]
    n = len(b)
    if n <= min_tail:
        return 0, []

    # 2. suffix sums of the batch means and of their squares
    suf = [0.0] * (n + 1)
    suf2 = [0.0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suf[i] = suf[i + 1] + b[i]
        suf2[i] = suf2[i + 1] + b[i] * b[i]

    # 3. for every candidate truncation point, the precision of the
    #    mean of what is left:  SS / m^2  with  SS = sum(x^2) - m*mean^2
    curve = []
    best_d, best_val = 0, float("inf")
    for d in range(0, n - min_tail):
        m = n - d
        mu = suf[d] / m
        ss = suf2[d] - m * mu * mu
        val = ss / (m * m)              # <-- the MSER statistic
        curve.append(val)
        if val < best_val:
            best_val, best_d = val, d

    return best_d * batch, curve


# 5. LAB 4 - CONFIDENCE INTERVALS


def batch_means_ci(x, k=20):
    # 95% confidence interval from one run, split into k batches.
    if len(x) < 2 * k:
        return (sum(x) / len(x) if x else 0.0), 0.0
    size = len(x) // k
    means = [sum(x[i * size:(i + 1) * size]) / size for i in range(k)]
    m = statistics.mean(means)
    s = statistics.stdev(means)
    t = T95.get(k - 1, 1.96)
    return m, t * s / math.sqrt(k)


def lag1_autocorrelation(x):
    """
    Sanity check for batch means: consecutive batch means should be
    almost uncorrelated, i.e. this value should be close to zero.
    """
    n = len(x)
    mu = statistics.mean(x)
    num = sum((x[i] - mu) * (x[i + 1] - mu) for i in range(n - 1))
    den = sum((v - mu) ** 2 for v in x)
    return num / den if den else 0.0


# 6. EXPERIMENTS
T95 = {2: 4.303, 4: 2.776, 9: 2.262, 14: 2.145, 19: 2.093, 29: 2.045,
       39: 2.023, 79: 1.990}

SIM_TIME = 2000.0      # long run, so the transient is a small fraction
WARMUP = 0.0           # collect everything: the detector needs the start


_CACHE = {}


def one_series(seed, init_mode="spread"):
    """Run once and return the waiting times in order of occurrence.
    Results are cached, so each configuration is simulated only once."""
    key = (seed, init_mode)
    if key not in _CACHE:
        sim = Simulation(seed=seed, init_mode=init_mode)
        sim.run()
        _CACHE[key] = ([w for (_, w) in sim.wait_series],
                       [t for (t, _) in sim.wait_series])
    return _CACHE[key]


# 6.1 detect the transient on one run
print("running one long simulation ...")
waits, times = one_series(seed=1)
print(f"  {len(waits)} observations over {SIM_TIME:.0f} min")

cut_idx, curve = mser5(waits)
cut_time = times[cut_idx] if cut_idx < len(times) else times[-1]
print(f"  MSER-5 truncation point: observation {cut_idx} "
      f"= {cut_time:.0f} min of simulated time")

smooth = welch_smooth(waits, w=300)

# 6.1b the same, but starting from a deliberately bad state 

print("\nsame run, fleet started entirely downtown ...")
waits_c, times_c = one_series(seed=1, init_mode="centre")
cut_c, curve_c = mser5(waits_c)
cut_time_c = times_c[cut_c] if cut_c < len(times_c) else times_c[-1]
smooth_c = welch_smooth(waits_c, w=300)
print(f"  MSER-5 truncation point: {cut_time_c:.0f} min")
print(f"  mean before truncation : {statistics.mean(waits_c):.3f} min")
print(f"  mean after truncation  : {statistics.mean(waits_c[cut_c:]):.3f} min")

# 6.2 does truncation change the answer? 
full_mean = statistics.mean(waits)
trunc_mean = statistics.mean(waits[cut_idx:])
print(f"  mean waiting time, no truncation : {full_mean:.3f} min")
print(f"  mean waiting time, truncated     : {trunc_mean:.3f} min")
print(f"  bias removed                     : {full_mean - trunc_mean:+.3f} min")

# 6.3 how stable is the detected cutoff across seeds? 
print("\nstability of the detected cutoff over 10 seeds ...")
cuts = []
for s in range(10):
    w, t = one_series(seed=300 + s)
    ci_, _ = mser5(w)
    cuts.append(t[ci_] if ci_ < len(t) else t[-1])
    print(f"  seed {300+s}: cutoff at {cuts[-1]:6.0f} min")
print(f"  median cutoff: {statistics.median(cuts):.0f} min")

# 6.4 confidence intervals: two methods 
print("\nconfidence intervals ...")
bm_mean, bm_half = batch_means_ci(waits[cut_idx:], k=20)
size = len(waits[cut_idx:]) // 20
bmeans = [statistics.mean(waits[cut_idx:][i * size:(i + 1) * size])
          for i in range(20)]
rho = lag1_autocorrelation(bmeans)
print(f"  batch means (1 run, 20 batches): {bm_mean:.3f} +/- {bm_half:.3f} min")
print(f"  lag-1 autocorrelation of the batch means: {rho:+.3f}")

rep_means = []
for s in range(10):
    w, _ = one_series(seed=300 + s)
    c, _ = mser5(w)
    rep_means.append(statistics.mean(w[c:]))
rep_m = statistics.mean(rep_means)
rep_h = T95[9] * statistics.stdev(rep_means) / math.sqrt(10)
print(f"  replications (10 runs)         : {rep_m:.3f} +/- {rep_h:.3f} min")

#  6.5 accuracy versus effort 
print("\nhalf-width versus number of replications ...")
REPS = [3, 5, 10]
pool = []
for s in range(max(REPS)):
    w, _ = one_series(seed=300 + s)
    c, _ = mser5(w)
    pool.append(statistics.mean(w[c:]))
half_vs_rep = []
for n in REPS:
    sub = pool[:n]
    h = T95.get(n - 1, 1.96) * statistics.stdev(sub) / math.sqrt(n)
    half_vs_rep.append(h)
    print(f"  n = {n:2d}  half-width = {h:.3f} min")

print("\nhalf-width versus number of batches (single run) ...")
BATCHES = [5, 10, 20, 40, 80]
half_vs_batch, rho_vs_batch = [], []
for k in BATCHES:
    m, h = batch_means_ci(waits[cut_idx:], k=k)
    sz = len(waits[cut_idx:]) // k
    bm = [statistics.mean(waits[cut_idx:][i * sz:(i + 1) * sz])
          for i in range(k)]
    r = lag1_autocorrelation(bm)
    half_vs_batch.append(h)
    rho_vs_batch.append(r)
    print(f"  k = {k:3d}  half-width = {h:.3f} min   lag-1 rho = {r:+.3f}")



# 7. PLOTS
fig, ax = plt.subplots(2, 2, figsize=(12, 8))

# 1 - the transient and the detected cutoff
ax[0][0].plot(times_c, smooth_c, lw=1.8, color="crimson",
              label="fleet starts downtown")
ax[0][0].plot(times, smooth, lw=1.8, color="#1f4e79",
              label="fleet starts spread out")
ax[0][0].axvline(cut_time_c, color="crimson", ls="--", lw=1.4,
                 label=f"MSER-5 cutoff = {cut_time_c:.0f} min")
ax[0][0].axvline(cut_time, color="#1f4e79", ls="--", lw=1.4,
                 label=f"MSER-5 cutoff = {cut_time:.0f} min")
ax[0][0].set_xlim(0, min(600, SIM_TIME))
ax[0][0].set_xlabel("simulation time [min]")
ax[0][0].set_ylabel("waiting time, smoothed [min]")
ax[0][0].set_title("1. Transient depends on the initial state")
ax[0][0].legend(fontsize=8)

# 2 - the MSER statistic
ax[0][1].plot([i * 5 for i in range(len(curve))], curve,
              lw=1.0, color="#333")
ax[0][1].axvline(cut_idx, color="crimson", ls="--", lw=1.6)
ax[0][1].set_xlabel("candidate truncation point [observations]")
ax[0][1].set_ylabel("MSER statistic")
ax[0][1].set_title("2. The rule picks the minimum")
ax[0][1].set_yscale("log")

# 3 - half-width versus replications
ax[1][0].plot(REPS, half_vs_rep, "o-", color="darkviolet")
ax[1][0].set_xlabel("number of replications")
ax[1][0].set_ylabel("95% CI half-width [min]")
ax[1][0].set_title("3. Precision versus effort")

# 4 - batch means: precision and correlation
ax[1][1].plot(BATCHES, half_vs_batch, "s-", color="darkorange",
              label="half-width")
ax[1][1].set_xlabel("number of batches")
ax[1][1].set_ylabel("95% CI half-width [min]", color="darkorange")
ax[1][1].set_xscale("log")
a2 = ax[1][1].twinx()
a2.plot(BATCHES, rho_vs_batch, "^--", color="#1f4e79")
a2.axhline(0, color="#999", lw=0.8)
a2.set_ylabel("lag-1 autocorrelation", color="#1f4e79")
ax[1][1].set_title("4. Batch means: precision and correlation")

for row in ax:
    for a in row:
        a.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("turin_transient.png", dpi=130)
plt.show()
print("\nsaved as turin_transient.png")