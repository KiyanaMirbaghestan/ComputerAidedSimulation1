import heapq
import math
import random
import statistics
from collections import deque
 
import matplotlib.pyplot as plt
 
 

# 1. PARAMETERS
CITY_W, CITY_H = 10.0, 8.0
CENTRE = (5.2, 4.3)              # roughly Piazza Castello
 
N_TAXIS      = 650               # deliberately tight, so the effects are visible
SPEED_TAXI   = 20.0              # km/h
SPEED_WALK   = 5.0               # km/h
P_WALK_PREF  = 0.40
MAX_WALK_KM  = 0.8
CAP_SCALE    = 5
 
DAY          = 1440.0            # one simulated day [min]
N_DAYS       = 1                 # days per replication
SIM_TIME     = DAY * N_DAYS
 
# rebalancing
REBAL_PERIOD = 15.0              # how often the operator intervenes [min]
MAX_MOVES    = 100               # how many taxis may be moved per round
DECAY        = 0.6               # memory of the demand estimator
 
MONITOR      = 15.0              # how often we sample the fleet distribution
 
V_TAXI = SPEED_TAXI / 60.0
V_WALK = SPEED_WALK / 60.0
 
 
# demand profile: users per minute, one value per hour 
LAMBDA_HOUR = [3, 3, 3, 3, 3, 3,      # 00-05  night
               12, 30, 30, 20, 14, 14,  # 06-11  morning peak
               16, 16, 12, 12,          # 12-15  midday
               18, 28, 28, 20,          # 16-19  evening peak
               12, 12, 8, 8]            # 20-23  evening
LAMBDA_MAX = max(LAMBDA_HOUR)
 
 
def lam_at(t):
    return LAMBDA_HOUR[int(t // 60) % 24]
 
 
def od_pattern(t):
    #(p_inbound, p_outbound) at time t; the rest is uniform->uniform.
    h = int(t // 60) % 24
    if 6 <= h < 11:
        return 0.65, 0.10        # morning: everybody goes downtown
    if 16 <= h < 20:
        return 0.10, 0.65        # evening: everybody leaves downtown
    return 0.30, 0.30
 
 

# 2. THE CITY
def manhattan(ax, ay, bx, by):
    return abs(ax - bx) + abs(ay - by)
 
 
def uniform_point():
    return random.uniform(0, CITY_W), random.uniform(0, CITY_H)
 
 
def centre_point():
    # A point near the city centre.
    for _ in range(20):
        x = random.gauss(CENTRE[0], 1.0)
        y = random.gauss(CENTRE[1], 1.0)
        if 0 <= x <= CITY_W and 0 <= y <= CITY_H:
            return x, y
    return CENTRE
 
 
def periphery_point():
    # A point away from the centre.
    for _ in range(20):
        x, y = uniform_point()
        if manhattan(x, y, *CENTRE) > 2.0:
            return x, y
    return uniform_point()
 
 
def sample_od(t):
    # Origin and destination, according to the time of day.
    p_in, p_out = od_pattern(t)
    u = random.random()
    if u < p_in:
        return periphery_point(), centre_point()
    if u < p_in + p_out:
        return centre_point(), periphery_point()
    return uniform_point(), uniform_point()
 
 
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
        self.parked = deque()
        self.incoming = 0
        self.demand = 0.0        # decaying estimate of local demand
        self.central = manhattan(x, y, *CENTRE) < 2.0
 
    def free_slots(self):
        return self.capacity - len(self.parked) - self.incoming
 
 
class Taxi:
    def __init__(self):
        self.km_paid = 0.0
        self.km_pickup = 0.0
        self.km_return = 0.0
        self.km_rebal = 0.0
        self.time_paid = 0.0
 
 

# 3. THE SIMULATOR
class Simulation:
 
    def __init__(self, seed=1, n_taxis=N_TAXIS, max_moves=MAX_MOVES):
        random.seed(seed)
        self.max_moves = max_moves
        self.now = 0.0
        self.fes = []
        self._seq = 0
 
        self.stands = [Stand(x, y, c * CAP_SCALE) for (x, y, c) in STANDS_RAW]
        self.taxis = [Taxi() for _ in range(n_taxis)]
        self._park_initial_fleet()
 
        # per-hour statistics
        self.wait_sum = [0.0] * 24
        self.wait_n = [0] * 24
        self.lost = [0] * 24
        self.req = [0] * 24
        self.central_share = []       # (time, fraction of idle fleet downtown)
        self.n_moves = 0
 
    def _park_initial_fleet(self):
        i = 0
        for taxi in self.taxis:
            for _ in range(len(self.stands)):
                s = self.stands[i % len(self.stands)]
                i += 1
                if s.free_slots() > 0:
                    s.parked.append(taxi)
                    break
 
    # engine 
    def schedule(self, delay, kind, data=None):
        self._seq += 1
        heapq.heappush(self.fes, (self.now + delay, self._seq, kind, data))
 
    def run(self):
        self.schedule(random.expovariate(LAMBDA_MAX), "candidate")
        self.schedule(REBAL_PERIOD, "rebalance")
        self.schedule(MONITOR, "monitor")
        while self.fes:
            t, _, kind, data = heapq.heappop(self.fes)
            if t > SIM_TIME:
                break
            self.now = t
            getattr(self, kind)(data)
        return self.results()
 
    def hour(self):
        return int(self.now // 60) % 24
 
    # helpers 
    def nearest(self, x, y, predicate):
        best, best_d = None, float("inf")
        for s in self.stands:
            if predicate(s):
                d = manhattan(x, y, s.x, s.y)
                if d < best_d:
                    best, best_d = s, d
        return best, best_d
 
    def send_to_stand(self, taxi, x, y, rebalancing=False):
        # Drive an idle taxi to the nearest stand with a free slot.
        stand, d = self.nearest(x, y, lambda s: s.free_slots() > 0)
        if stand is None:
            stand, d = self.nearest(x, y, lambda s: True)
        stand.incoming += 1
        if rebalancing:
            taxi.km_rebal += d
        else:
            taxi.km_return += d
        self.schedule(d / V_TAXI, "park", (taxi, stand))
 
    def start_trip(self, taxi, ox, oy, dest):
        dx, dy = dest
        d = manhattan(ox, oy, dx, dy)
        taxi.km_paid += d
        taxi.time_paid += d / V_TAXI
        self.schedule(d / V_TAXI, "dropoff", (taxi, dx, dy))
 
    def dispatch(self, ox, oy, dest, t_request):
        stand, d = self.nearest(ox, oy, lambda s: bool(s.parked))
        if stand is None:
            self.lost[self.hour()] += 1
            return
        taxi = stand.parked.popleft()
        taxi.km_pickup += d
        self.schedule(d / V_TAXI, "pickup", (taxi, ox, oy, dest, t_request))
 
    # events 
    def candidate(self, _):
        # Thinning: a candidate arrival that may be rejected.
        self.schedule(random.expovariate(LAMBDA_MAX), "candidate")
        if random.random() > lam_at(self.now) / LAMBDA_MAX:
            return                                    # rejected, no user
 
        h = self.hour()
        self.req[h] += 1
        (ox, oy), dest = sample_od(self.now)
 
        # the nearest stand to the origin records the demand
        near, d_near = self.nearest(ox, oy, lambda s: True)
        near.demand += 1.0
 
        if random.random() < P_WALK_PREF and d_near <= MAX_WALK_KM:
            self.schedule(d_near / V_WALK, "reach_stand",
                          (near, dest, self.now))
        else:
            self.dispatch(ox, oy, dest, self.now)
 
    def reach_stand(self, data):
        stand, dest, t_request = data
        if stand.parked:
            taxi = stand.parked.popleft()
            h = int(t_request // 60) % 24
            self.wait_sum[h] += self.now - t_request
            self.wait_n[h] += 1
            self.start_trip(taxi, stand.x, stand.y, dest)
        else:
            self.dispatch(stand.x, stand.y, dest, t_request)
 
    def pickup(self, data):
        taxi, ox, oy, dest, t_request = data
        h = int(t_request // 60) % 24
        self.wait_sum[h] += self.now - t_request
        self.wait_n[h] += 1
        self.start_trip(taxi, ox, oy, dest)
 
    def dropoff(self, data):
        taxi, x, y = data
        self.send_to_stand(taxi, x, y)
 
    def park(self, data):
        taxi, stand = data
        stand.incoming -= 1
        stand.parked.append(taxi)
 
    def monitor(self, _):
        self.schedule(MONITOR, "monitor")
        idle = sum(len(s.parked) for s in self.stands)
        downtown = sum(len(s.parked) for s in self.stands if s.central)
        # when the whole fleet is busy the fraction is undefined
        share = downtown / idle if idle else float("nan")
        self.central_share.append((self.now, share))
 
    def rebalance(self, _):
        self.schedule(REBAL_PERIOD, "rebalance")
 
        # fade the demand memory
        for s in self.stands:
            s.demand *= DECAY
 
        if self.max_moves <= 0:
            return
 
        idle_total = sum(len(s.parked) for s in self.stands)
        dem_total = sum(s.demand for s in self.stands)
        if idle_total == 0 or dem_total == 0:
            return
 
        # how many idle taxis each stand should ideally hold
        target = {s: idle_total * s.demand / dem_total for s in self.stands}
 
        deficit = sorted((s for s in self.stands
                          if target[s] - len(s.parked) > 1),
                         key=lambda s: len(s.parked) - target[s])
        surplus = [s for s in self.stands if len(s.parked) - target[s] > 1]
 
        moves = 0
        for need in deficit:
            if moves >= self.max_moves:
                break
            # nearest stand that can spare a taxi
            best, best_d = None, float("inf")
            for s in surplus:
                if len(s.parked) - target[s] > 1 and s.parked:
                    d = manhattan(need.x, need.y, s.x, s.y)
                    if d < best_d:
                        best, best_d = s, d
            if best is None or need.free_slots() <= 0:
                continue
            taxi = best.parked.popleft()
            need.incoming += 1
            taxi.km_rebal += best_d
            self.schedule(best_d / V_TAXI, "park", (taxi, need))
            moves += 1
            self.n_moves += 1
 
    # output 
    def results(self):
        paid = sum(t.km_paid for t in self.taxis)
        pick = sum(t.km_pickup for t in self.taxis)
        ret = sum(t.km_return for t in self.taxis)
        reb = sum(t.km_rebal for t in self.taxis)
        empty = pick + ret + reb
        tot_req = sum(self.req)
 
        return {
            "wait_by_hour": [self.wait_sum[h] / self.wait_n[h]
                             if self.wait_n[h] else 0.0 for h in range(24)],
            "loss_by_hour": [100 * self.lost[h] / self.req[h]
                             if self.req[h] else 0.0 for h in range(24)],
            "central_share": self.central_share,
            "wait_mean": (sum(self.wait_sum) / sum(self.wait_n)
                          if sum(self.wait_n) else 0.0),
            "loss_mean": 100 * sum(self.lost) / tot_req if tot_req else 0.0,
            "deadhead": 100 * empty / (empty + paid) if empty + paid else 0.0,
            "km_rebal": reb,
            "km_total": empty + paid,
            "moves": self.n_moves,
        }
 
 

# 4. EXPERIMENTS

N_REP = 5
T95 = {4: 2.776, 9: 2.262}
 
 
def mean_ci(vals):
    n = len(vals)
    m = statistics.mean(vals)
    if n < 2:
        return m, 0.0
    return m, T95.get(n - 1, 1.96) * statistics.stdev(vals) / math.sqrt(n)
 
 
def replicate(max_moves, n_rep=N_REP):
    return [Simulation(seed=200 + r, max_moves=max_moves).run()
            for r in range(n_rep)]
 
 
print("simulating WITHOUT rebalancing ...")
off = replicate(0)
print("simulating WITH rebalancing ...")
on = replicate(MAX_MOVES)
 
 
def hourly(runs, key):
    m, e = [], []
    for h in range(24):
        vals = [r[key][h] for r in runs]
        a, b = mean_ci(vals)
        m.append(a)
        e.append(b)
    return m, e
 
 
wait_off, wait_off_e = hourly(off, "wait_by_hour")
wait_on, wait_on_e = hourly(on, "wait_by_hour")
loss_off, _ = hourly(off, "loss_by_hour")
loss_on, _ = hourly(on, "loss_by_hour")
 
 
def share_curve(runs):
    # Average the 'fraction downtown' curves over replications.
    n = min(len(r["central_share"]) for r in runs)
    times = [runs[0]["central_share"][i][0] for i in range(n)]
    vals = []
    for i in range(n):
        good = [r["central_share"][i][1] for r in runs
                if not math.isnan(r["central_share"][i][1])]
        vals.append(statistics.mean(good) if good else float("nan"))
    return [t / 60 for t in times], vals
 
 
sh_t, sh_off = share_curve(off)
_, sh_on = share_curve(on)
 
print("\nsweeping rebalancing intensity ...")
INTENSITY = [0, 25, 50, 100, 200]
sw_wait, sw_wait_e, sw_dead, sw_loss = [], [], [], []
for mv in INTENSITY:
    runs = replicate(mv)
    a, b = mean_ci([r["wait_mean"] for r in runs])
    sw_wait.append(a)
    sw_wait_e.append(b)
    sw_dead.append(statistics.mean(r["deadhead"] for r in runs))
    sw_loss.append(statistics.mean(r["loss_mean"] for r in runs))
    print(f"  max_moves = {mv:3d}   wait = {a:5.2f} min   "
          f"loss = {sw_loss[-1]:5.2f} %   deadhead = {sw_dead[-1]:5.1f} %")
 
 

# 5. PLOTS
hours = list(range(24))
fig, ax = plt.subplots(2, 3, figsize=(17, 9))
 
# 1 - the demand profile
ax[0][0].step(hours, LAMBDA_HOUR, where="mid", color="#333")
ax[0][0].fill_between(hours, LAMBDA_HOUR, step="mid", alpha=0.2, color="#333")
ax[0][0].set_xlabel("hour of day")
ax[0][0].set_ylabel("arrival rate [users / min]")
ax[0][0].set_title("1. The demand is not stationary")
 
# 2 - waiting time over the day
ax[0][1].errorbar(hours, wait_off, yerr=wait_off_e, fmt="o-",
                  color="crimson", capsize=3, label="no rebalancing")
ax[0][1].errorbar(hours, wait_on, yerr=wait_on_e, fmt="s-",
                  color="seagreen", capsize=3, label="with rebalancing")
ax[0][1].set_xlabel("hour of day")
ax[0][1].set_ylabel("mean waiting time [min]")
ax[0][1].set_title("2. Waiting time over the day")
ax[0][1].legend(fontsize=9)
 
# 3 - unserved requests
ax[0][2].plot(hours, loss_off, "o-", color="crimson", label="no rebalancing")
ax[0][2].plot(hours, loss_on, "s-", color="seagreen", label="with rebalancing")
ax[0][2].set_xlabel("hour of day")
ax[0][2].set_ylabel("unserved requests [%]")
ax[0][2].set_title("3. Requests with no taxi available")
ax[0][2].legend(fontsize=9)
 
# 4 - where the idle fleet sits
ax[1][0].plot(sh_t, [100 * v for v in sh_off], color="crimson", lw=1.2,
              label="no rebalancing")
ax[1][0].plot(sh_t, [100 * v for v in sh_on], color="seagreen", lw=1.2,
              label="with rebalancing")
ax[1][0].set_xlabel("hour of day")
ax[1][0].set_ylabel("idle taxis parked downtown [%]")
ax[1][0].set_title("4. The fleet drifts downtown in the morning")
ax[1][0].legend(fontsize=9)
 
# 5 - intensity sweep: the price of rebalancing
ax[1][1].errorbar(INTENSITY, sw_wait, yerr=sw_wait_e, fmt="o-",
                  color="darkviolet", capsize=4)
ax[1][1].set_xlabel("max taxis moved per 15 min")
ax[1][1].set_ylabel("mean waiting time [min]")
ax[1][1].set_title("5. More rebalancing, shorter waits")
a2 = ax[1][1].twinx()
a2.plot(INTENSITY, sw_dead, "^--", color="darkorange")
a2.set_ylabel("empty km [% of total]", color="darkorange")
a2.tick_params(axis="y", colors="darkorange")
 
# 6 - the trade-off
ax[1][2].plot(sw_dead, sw_wait, "D-", color="darkorange")
for mv, d, w in zip(INTENSITY, sw_dead, sw_wait):
    ax[1][2].annotate(str(mv), (d, w), textcoords="offset points",
                      xytext=(7, 5), fontsize=9)
ax[1][2].set_xlabel("empty km [% of total]")
ax[1][2].set_ylabel("mean waiting time [min]")
ax[1][2].set_title("6. What rebalancing costs (label = intensity)")
 
for row in ax:
    for a in row:
        a.grid(alpha=0.3)
 
plt.tight_layout()
plt.savefig("turin_dynamic.png", dpi=130)
plt.show()
 
print(f"\nwithout rebalancing: wait = {statistics.mean(r['wait_mean'] for r in off):.2f} min,"
      f" loss = {statistics.mean(r['loss_mean'] for r in off):.2f} %,"
      f" deadhead = {statistics.mean(r['deadhead'] for r in off):.1f} %")
print(f"with rebalancing   : wait = {statistics.mean(r['wait_mean'] for r in on):.2f} min,"
      f" loss = {statistics.mean(r['loss_mean'] for r in on):.2f} %,"
      f" deadhead = {statistics.mean(r['deadhead'] for r in on):.1f} %")
print("\nsaved as turin_dynamic.png")