import heapq
import math
import random
import statistics
from collections import deque
import matplotlib.pyplot as plt
# 1. PARAMETERS (time is in minutes and distance is in km)
CITY_W, CITY_H = 10.0, 8.0  # modelled area 
N_TAXIS        = 1450       # real Turin fleet
LAMBDA         = 20.0       # users per minute
P_WALK_PREF    = 0.40       # What percentage prefer go on foot?
MAX_WALK_KM    = 0.8        # but only if one is within this distance otherwise they give up and call instead
SPEED_TAXI     = 20.0       # km/h, average urban speed
SPEED_WALK     = 5.0        # km/h
CAPACITY_SCALE = 5          # bigger stands, so all the taxis can park
SIM_TIME       = 1200       # length of one run [min]
WARMUP         = 200.0      # ignore statistics before this time
SEED           = 42
V_TAXI = SPEED_TAXI / 60.0     # km per minute
V_WALK = SPEED_WALK / 60.0
 
# 2. THE CITY
def manhattan(ax, ay, bx, by):
    # Distance is in street not a straight line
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
 
    def __init__(self, seed=SEED, n_taxis=N_TAXIS, lam=LAMBDA):
        random.seed(seed)
        self.lam = lam
        self.now = 0.0
        self.fes = []
        self._seq = 0
 
        self.stands = [Stand(x, y, c * CAPACITY_SCALE)
                       for (x, y, c) in STANDS_RAW]
        self.taxis = [Taxi(i) for i in range(n_taxis)]
        self._park_initial_fleet()
 
        # statistics (only collected after the warm-up)
        self.wait_call = []        # dispatch waiting time, users who called
        self.wait_fallback = []    # dispatch wait, walkers who found no taxi
        self.walk_time = []        # walking time of users who walked
        self.n_call = self.n_call_lost = 0
        self.n_walk = self.n_walk_lost = self.n_fallback = 0
 
        # every waiting time with its timestamp, warm-up included,
        # used only to draw the transient plot
        self.wait_series = []
 
    # setup
    def _park_initial_fleet(self):
        # Taxis go everywhere. If a station is full it will go for next station.
        i = 0
        for taxi in self.taxis:
            for _ in range(len(self.stands)):
                stand = self.stands[i % len(self.stands)]
                i += 1
                if stand.free_slots() > 0:
                    stand.parked.append(taxi)
                    break
 
    # engine 
    def schedule(self, delay, kind, data=None):
        # put a new event in the list, delay minutes from now
        self._seq += 1
        heapq.heappush(self.fes, (self.now + delay, self._seq, kind, data))
 
    def run(self):
        # take the closest event, jump the clock to it, execute it
        self.schedule(random.expovariate(self.lam), "user_arrival")
        while self.fes:
            t, _, kind, data = heapq.heappop(self.fes)
            if t > SIM_TIME:
                break
            self.now = t
            getattr(self, kind)(data)
        return self.results()
 
    def recording(self):
        # true when warm-up period is over.
        return self.now >= WARMUP
 
    # helpers
    # these three look for the closest stand, but with different conditions
    def nearest_stand_with_taxi(self, x, y):
        # For the stand which has taxi
        best, best_d = None, float("inf")
        for s in self.stands:
            if s.parked:
                d = manhattan(x, y, s.x, s.y)
                if d < best_d:
                    best, best_d = s, d
        return best, best_d
 
    def nearest_stand_any(self, x, y):
        # For pedestriants
        best, best_d = None, float("inf")
        for s in self.stands:
            d = manhattan(x, y, s.x, s.y)
            if d < best_d:
                best, best_d = s, d
        return best, best_d
 
    def nearest_stand_with_space(self, x, y):
        # When the taxi comes back
        best, best_d = None, float("inf")
        for s in self.stands:
            if s.free_slots() > 0:
                d = manhattan(x, y, s.x, s.y)
                if d < best_d:
                    best, best_d = s, d
        return best, best_d
 
    def start_trip(self, taxi, ox, oy):
        # the user is inside, now go to a random destination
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
 
        # walk or call? 
        # two conditions: he prefers to walk, and a stand is close
        walks = False
        if random.random() < P_WALK_PREF:
            stand, d_walk = self.nearest_stand_any(ux, uy)
            if d_walk <= MAX_WALK_KM:
                walks = True
 
        if walks:
            # he walks to the closest stand
            if self.recording():
                self.n_walk += 1
            self.schedule(d_walk / V_WALK, "reach_stand",
                          (stand, d_walk / V_WALK))
        else:
            # he calls a taxi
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
            # self.now goes with it, to compute the waiting time later
 
    def pickup(self, data):
        taxi, ux, uy, t_request, tag = data
        wait = self.now - t_request
        self.wait_series.append((self.now, wait))
        # this one always, even before warm-up, for the transient plot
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
 
        # the stand is empty, so he calls from there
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
        # self.now goes with it, to compute the waiting time later
    def dropoff(self, data):
        taxi, x, y = data
        stand, d = self.nearest_stand_with_space(x, y)
        if stand is None:                           # this should never happen with our capacities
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
        # the taxi arrived, free the reservation and park it
 
# output
    def results(self):
        obs = SIM_TIME - WARMUP
        n = len(self.taxis)
        busy = sum(t.time_with_passenger for t in self.taxis)
        empty = sum(t.time_empty for t in self.taxis) # empty = driving with no passenger, not parked at a stand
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
            "occupancy":  100 * (busy + empty) / (n * SIM_TIME),   # on the road, full or empty
            "deadhead":   100 * km_e / (km_e + km_p) if km_e + km_p else 0.0,  # km with no passenger
            "n_call":     self.n_call,
            "n_walk":     self.n_walk,
            "obs_time":   obs,
        }
 
# 4. ONE EXAMPLE RUN
r = Simulation().run()
tot = r["n_call"] + r["n_walk"]
print(f"--- one run: {N_TAXIS} taxis, lambda = {LAMBDA}/min ---\n")
print(f"users who called           : {r['n_call']}  ({100*r['n_call']/tot:.1f} %)")
print(f"users who walked           : {r['n_walk']}  ({100*r['n_walk']/tot:.1f} %)")
print(f"mean waiting time (call)   : {r['wait_call']:.2f} min")
print(f"mean walking time (stand)  : {r['walk_time']:.2f} min")
print(f"walkers finding empty stand: {r['fallback']:.2f} %")
print(f"lost calls                 : {r['loss_call']:.2f} %")
print(f"taxi utilization (paid)    : {r['util']:.1f} %")
print(f"deadhead ratio             : {r['deadhead']:.1f} % of km empty")
print()
 
 

# 5. EXPERIMENTS
# shorter runs, so the whole sweep finishes in about a minute
SIM_TIME = 1200.0
WARMUP   = 200.0
 
FLEETS  = [400, 600, 800, 1000, 1200, 1450, 1800]
LAMBDAS = [10, 20, 30, 40, 50, 60]
N_RUNS  = 5
 
T95 = {4: 2.776, 9: 2.262, 19: 2.093}
 
 
def mean_ci(values):
    # Mean and half-width of the 95 % confidence interval.
    n = len(values)
    m = statistics.mean(values)
    if n < 2:
        return m, 0.0
    s = statistics.stdev(values)
    # if n - 1 is not in T95, use 1.96
    return m, T95.get(n - 1, 1.96) * s / math.sqrt(n)
    # t values for 95 %, key = n - 1 (5, 10 or 20 runs)
 
 
def sweep(key, values, n_runs=N_RUNS):
    # Run the simulator N_RUNS times for every value, collect the KPIs.
    out = {k: ([], []) for k in ("wait_call", "loss_call", "util", "walk_time")}
    for v in values:
        # change only the fleet, or only the demand
        kwargs = {"n_taxis": v} if key == "fleet" else {"lam": v}
        # fixed seeds, so we get the same numbers every time
        runs = [Simulation(seed=100 + r, **kwargs).run() for r in range(n_runs)]
        for k, (means, errs) in out.items():
            m, e = mean_ci([r[k] for r in runs])
            means.append(m)
            errs.append(e)
        # [0][-1] = the mean we just added
        print(f"  {key} = {v:5}  wait = {out['wait_call'][0][-1]:5.2f} min"
              f"   loss = {out['loss_call'][0][-1]:5.2f} %"
              f"   util = {out['util'][0][-1]:5.1f} %")
    return out
 
 

# EXPERIMENT 0 
# one run from time 0, to see when the waiting time becomes stable
print("transient run...")
WARMUP = 0.0    # this run has no warm-up, we want to see the start
sim = Simulation(seed=1)
sim.run()
WARMUP = 200.0   # back to normal for the next experiments
 
BIN = 25.0     # minutes per bin
bins = {}
for t, w in sim.wait_series:
    b = int(t // BIN)
    bins.setdefault(b, []).append(w)
tr_x = [(b + 0.5) * BIN for b in sorted(bins)]
tr_y = [statistics.mean(bins[b]) for b in sorted(bins)]
 


# EXPERIMENT 1 - fleet size
print("\nsweeping fleet size...")
by_fleet = sweep("fleet", FLEETS)
 

# EXPERIMENT 2 - arrival rate
print("\nsweeping arrival rate...")
by_lambda = sweep("lambda", LAMBDAS)
 
 

# PLOTS
fig, ax = plt.subplots(2, 3, figsize=(16, 9))
 
# 1 - transient
ax[0][0].plot(tr_x, tr_y, lw=1.2, color="#555")
ax[0][0].axvline(200, color="crimson", ls="--", lw=1.5)
ax[0][0].text(215, max(tr_y) * 0.95, "warm-up\ncut-off",
              color="crimson", fontsize=9)
ax[0][0].set_xlabel("simulation time [min]")
ax[0][0].set_ylabel("mean waiting time [min]")
ax[0][0].set_title("1. Transient: is 200 min enough?")
 
# 2 - waiting vs fleet
m, e = by_fleet["wait_call"]
ax[0][1].errorbar(FLEETS, m, yerr=e, fmt="o-", capsize=4)
ax[0][1].set_xlabel("fleet size")
ax[0][1].set_ylabel("mean waiting time [min]")
ax[0][1].set_title("2. Waiting time vs fleet size")
 
# 3 - loss vs fleet
m, e = by_fleet["loss_call"]
ax[0][2].errorbar(FLEETS, m, yerr=e, fmt="s-", color="crimson", capsize=4)
ax[0][2].set_xlabel("fleet size")
ax[0][2].set_ylabel("lost calls [%]")
ax[0][2].set_title("3. Unserved requests vs fleet size")
 
# 4 - utilization vs fleet
m, e = by_fleet["util"]
ax[1][0].errorbar(FLEETS, m, yerr=e, fmt="^-", color="seagreen", capsize=4)
ax[1][0].set_xlabel("fleet size")
ax[1][0].set_ylabel("utilization [%]")
ax[1][0].set_title("4. Taxi utilization vs fleet size")
 
# 5 - waiting vs arrival rate
m, e = by_lambda["wait_call"]
ax[1][1].errorbar(LAMBDAS, m, yerr=e, fmt="o-", color="darkviolet", capsize=4)
ax[1][1].set_xlabel("arrival rate [users / min]")
ax[1][1].set_ylabel("mean waiting time [min]")
ax[1][1].set_title("5. Waiting time vs demand (fleet = 1450)")
 
# 6 - trade-off
wm, we = by_fleet["wait_call"]
um, ue = by_fleet["util"]
ax[1][2].errorbar(um, wm, yerr=we, xerr=ue, fmt="D-",
                  color="darkorange", capsize=3)
for n, u, w in zip(FLEETS, um, wm):
    ax[1][2].annotate(str(n), (u, w), textcoords="offset points",
                      xytext=(6, 5), fontsize=8)
ax[1][2].set_xlabel("taxi utilization [%]")
ax[1][2].set_ylabel("mean waiting time [min]")
ax[1][2].set_title("6. Trade-off (label = fleet size)")
 
for row in ax:
    for a in row:
        a.grid(alpha=0.3)
 
plt.tight_layout()
plt.savefig("turin_experiments.png", dpi=130)
plt.show()
print("\nsaved as turin_experiments.png")