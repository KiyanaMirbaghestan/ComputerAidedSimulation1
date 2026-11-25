
# Geography of Turin
import math
import random
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

# Size and shape of the city
W, H = 10.0, 8.0          # city bounding box [km]
CENTRE = (5.2, 4.3)       # roughly Piazza Castello
 
# Po river, points from south to north
RIVER = [(6.6, 0.0), (6.3, 1.5), (6.0, 3.0), (6.05, 4.3),
         (6.35, 5.6), (6.9, 6.8), (7.4, 8.0)]
  
def river_x_at(y):
    """finds where the river is at height y."""
    for (x0, y0), (x1, y1) in zip(RIVER, RIVER[1:]):
        if y0 <= y <= y1:
            f = (y - y0) / (y1 - y0)
            return x0 + f * (x1 - x0)
    return RIVER[-1][0]

# Taxi stands
# The real ones I know, with approximate position and number of slots
NAMED_STANDS = [
    ("Porta Nuova",        5.05, 3.75, 20),
    ("Porta Susa",         4.60, 4.60, 16),
    ("Piazza Castello",    5.30, 4.40, 12),
    ("Piazza Statuto",     4.45, 4.90, 10),
    ("Piazza Vittorio",    5.85, 4.35, 10),
    ("Molinette",          5.75, 2.95, 10),
    ("Lingotto",           5.25, 1.80, 10),
    ("Piazza Bengasi",     5.55, 1.15,  8),
    ("Politecnico",        4.60, 3.85,  8),
    ("Parco Dora",         4.05, 5.45,  8),
    ("Piazza Rebaudengo",  5.00, 6.55,  8),
    ("Mirafiori",          3.45, 1.55,  8),
]
 
N_EXTRA = 68     # the others, I generate them 
SEED = 7         # fixed, so the map is always the same

def generate_stands():
    """puts the real stands first, then generates the others near the centre."""
    stands = [{"name": n, "x": x, "y": y, "cap": c}
              for (n, x, y, c) in NAMED_STANDS]
 
    gen = random.Random(SEED)
    while len(stands) < len(NAMED_STANDS) + N_EXTRA:
        # gaussian around the centre, so more stands downtown
        x = gen.gauss(CENTRE[0], 1.9)
        y = gen.gauss(CENTRE[1], 1.9)
 
        if not (0.4 < x < W - 0.4 and 0.4 < y < H - 0.4):
            continue
        if x > river_x_at(y) + 0.25:          # east of the river = hills, skip
            continue
        if any(math.hypot(x - s["x"], y - s["y"]) < 0.45 for s in stands):
            continue                           # too close to another stand
 
        d = math.hypot(x - CENTRE[0], y - CENTRE[1])
        cap = 6 if d < 1.5 else (4 if d < 3.0 else 3)
        stands.append({"name": "", "x": round(x, 2), "y": round(y, 2),
                       "cap": cap})
    return stands
 
 
STANDS = generate_stands()
 
# Colors for the map
PAPER   = "#eef1f3"
STREET  = "#d3dadf"
BOUND   = "#2b3a46"
WATER   = "#8fb4cc"
HILLS   = "#c8d2bd"
STAND   = "#1f4e79"
HUB     = "#d98324"
TEXT    = "#2b3a46"
 
fig, ax = plt.subplots(figsize=(9, 7.6))
fig.patch.set_facecolor(PAPER)
ax.set_facecolor(PAPER)
 
# Green area for the hills on the east side
hill = [(river_x_at(y), y) for y in [i * 0.2 for i in range(41)]]
hill += [(W, H), (W, 0)]
ax.add_patch(Polygon(hill, closed=True, facecolor=HILLS,
                     edgecolor="none", zorder=1))
 
# The grid of streets
for gx in [i * 0.5 for i in range(1, 20)]:
    ax.plot([gx, gx], [0, H], color=STREET, lw=0.6, zorder=2)
for gy in [i * 0.5 for i in range(1, 16)]:
    ax.plot([0, W], [gy, gy], color=STREET, lw=0.6, zorder=2)
 
# Main avenues, drawn thicker
for gx in [4.6, 5.2, 5.8]:
    ax.plot([gx, gx], [0, H], color="#b9c4cc", lw=1.8, zorder=3)
for gy in [3.8, 4.4]:
    ax.plot([0, W], [gy, gy], color="#b9c4cc", lw=1.8, zorder=3)
 
# The river
river_x = [p[0] for p in RIVER]
river_y = [p[1] for p in RIVER]
ax.plot(river_x, river_y, color=WATER, lw=7, solid_capstyle="round", zorder=4)
 
# Border of the modelled area
ax.add_patch(Rectangle((0, 0), W, H, fill=False, edgecolor=BOUND,
                       lw=1.6, zorder=5))
 
# Draw every stand as a dot
for s in STANDS:
    big = s["name"] != ""
    ax.scatter(s["x"], s["y"],
               s=s["cap"] * 11,
               color=HUB if big else STAND,
               edgecolor="white", linewidth=0.8,
               zorder=7 if big else 6,
               alpha=0.95 if big else 0.75)
 
LABEL_OFFSET = {           # Names overlap in the centre, so I move them by hand
    "Porta Nuova":      (10, -12),
    "Porta Susa":      (-62,   6),
    "Piazza Castello":  (  9,  10),
    "Piazza Statuto":  (-78,   4),
    "Piazza Vittorio":  ( 10,  -4),
    "Politecnico":     (-62,  -4),
    "Molinette":        ( 10,  -2),
}
 
for s in STANDS:
    if s["name"]:
        ax.annotate(s["name"], (s["x"], s["y"]),
                    textcoords="offset points",
                    xytext=LABEL_OFFSET.get(s["name"], (9, 5)),
                    fontsize=8, color=TEXT, zorder=9,
                    bbox=dict(boxstyle="round,pad=0.2", fc=PAPER,
                              ec="none", alpha=0.85))
 
# A 2 km line to show the scale
ax.plot([0.5, 2.5], [0.35, 0.35], color=BOUND, lw=2.5, zorder=8)
ax.text(1.5, 0.48, "2 km", ha="center", fontsize=8.5, color=TEXT, zorder=8)
 
# Text for the hills and the river
ax.text(8.3, 7.3, "Collina\ntorinese", fontsize=9, color="#6e7d62",
        ha="center", style="italic", zorder=8)
ax.text(6.0, 0.25, "Po", fontsize=9, color="#5b86a3",
        style="italic", zorder=8)
 
ax.set_title(f"Turin — modelled area and {len(STANDS)} taxi stands",
             fontsize=13, color=TEXT, pad=12)
ax.set_xlabel("x [km]", fontsize=9, color=TEXT)
ax.set_ylabel("y [km]", fontsize=9, color=TEXT)
ax.set_xlim(-0.4, W + 0.4)
ax.set_ylim(-0.4, H + 0.4)
ax.set_aspect("equal")
for side in ax.spines.values():
    side.set_visible(False)
ax.tick_params(labelsize=8, colors=TEXT, length=0)
 
plt.tight_layout()
plt.savefig("turin_map.png", dpi=150, facecolor=PAPER)
plt.show()
 
# Now some numbers about the model, computed with Monte Carlo
N_MC = 200_000          # How many random samples
SPEED_TAXI = 20.0       # km/h, average in city traffic
SPEED_WALK = 5.0        # km/h
LAMBDA = 20.0           # users per minute
P_WALK_PREF = 0.40      # how many prefer walking
MAX_WALK_KM = 0.8       # but only if a stand is closer than this
N_TAXIS = 1450          # the real fleet of Turin
 
gen = random.Random(12345)
 
 
def manhattan(ax, ay, bx, by):
    # distance in the streets, not direct line
    return abs(ax - bx) + abs(ay - by)
 
 
def nearest_stand_distance(x, y):
    # checks all 80 stands and returns the closest one
    return min(manhattan(x, y, s["x"], s["y"]) for s in STANDS)
 
 
print()
print("=" * 62)
print("MODEL CHARACTERISATION")
print("=" * 62)
 
# 1- How long is a trip
sum_manhattan = sum_euclid = 0.0
for _ in range(N_MC):
    ax, ay = gen.uniform(0, W), gen.uniform(0, H)
    bx, by = gen.uniform(0, W), gen.uniform(0, H)
    sum_manhattan += manhattan(ax, ay, bx, by)
    sum_euclid += math.hypot(ax - bx, ay - by)
avg_manhattan = sum_manhattan / N_MC
avg_euclid = sum_euclid / N_MC

print("\n1. TRIP LENGTH")
print(f"manhattan mean : {avg_manhattan:.2f} km   (formula W/3 + H/3 = {W/3 + H/3:.2f})")
print(f"euclidean mean : {avg_euclid:.2f} km")
print(f"euclidean is {100 * (1 - avg_euclid / avg_manhattan):.1f} % shorter,")
print(f"it would make the trips look too fast")
 
# 2- Can people reach a stand on foot
stand_distances = [nearest_stand_distance(gen.uniform(0, W), gen.uniform(0, H))
          for _ in range(N_MC // 10)]
stand_distances.sort()
avg_to_stand = sum(stand_distances) / len(stand_distances)
median_to_stand = stand_distances[len(stand_distances) // 2]
share_walkable = sum(1 for d in stand_distances if d <= MAX_WALK_KM) / len(stand_distances)

print("\n2. HOW FAR ARE THE STANDS")
print(f"mean distance to closest stand: {avg_to_stand:.2f} km")
print(f"median distance: {median_to_stand:.2f} km")
print(f"part of the city closer than {MAX_WALK_KM} km: {100 * share_walkable:.1f} %")
print(f"so from the {100 * P_WALK_PREF:.0f} % who prefer walking,")
print(f"only {100 * P_WALK_PREF * share_walkable:.1f} % of all users really can")
 
# 3- How long a taxi is busy with one user
taxi_speed_min = SPEED_TAXI / 60.0
t_paid = avg_manhattan / taxi_speed_min
t_pickup = avg_to_stand / taxi_speed_min      # stand -> user, approximate
t_return = avg_to_stand / taxi_speed_min      # user -> stand, approximate
t_service = t_paid + t_pickup + t_return

print("\n3. SERVICE TIME PER REQUEST")
print(f"with passenger  : {t_paid:5.1f} min")
print(f"empty to user   : {t_pickup:5.1f} min")
print(f"empty to stand  : {t_return:5.1f} min")
print(f"total busy time : {t_service:5.1f} min")

# 4- How many taxis are busy, and how much do we need
offered = LAMBDA * t_service          # Little's law
util_paid = LAMBDA * t_paid / N_TAXIS
util_all = offered / N_TAXIS

print("\n4. OFFERED LOAD")
print(f"Little's law: {LAMBDA:.0f} users/min x {t_service:.1f} min = {offered:.0f} taxis busy")
print(f"with {N_TAXIS} taxis this means:")
print(f"utilisation with passenger : {100 * util_paid:.1f} %")
print(f"occupancy including empty  : {100 * util_all:.1f} %")
print(f"a fleet smaller than {offered:.0f} cannot serve this demand")
print(f"these numbers are what the simulator should reproduce")

# 5- Tables for the report
print("\n5. PARAMETERS")
rows = [
    ("W x H", "modelled area [km]", f"{W:.0f} x {H:.0f}"),
    ("N", "fleet size [vehicles]", f"{N_TAXIS}"),
    ("lambda", "arrival rate [users/min]", f"{LAMBDA:.0f}"),
    ("v_t", "taxi speed [km/h]", f"{SPEED_TAXI:.0f}"),
    ("v_w", "walking speed [km/h]", f"{SPEED_WALK:.0f}"),
    ("p_w", "share preferring to walk", f"{P_WALK_PREF:.2f}"),
    ("d_max", "max walking distance [m]", f"{MAX_WALK_KM * 1000:.0f}"),
    ("S", "number of stands", f"{len(STANDS)}"),
    ("C", "total stand capacity [slots]",
     f"{sum(s['cap'] for s in STANDS)}"),
]
for sym, desc, val in rows:
    print(f"   {sym:<8} {desc:<32} {val:>10}")

print("\n6. PERFORMANCE INDICATORS")
kpis = [
    ("waiting time", "from request to pick-up, per user"),
    ("walking time", "time walking, per walking user"),
    ("unserved requests", "users who find no free taxi"),
    ("fallback rate", "walkers who find the stand empty"),
    ("utilisation", "time with a passenger / total time"),
    ("deadhead ratio", "km driven empty / total km"),
]
for name, desc in kpis:
    print(f"   {name:<20} {desc}")

print()
print("=" * 62)


# Second figure: the two distributions
fig2, ax2 = plt.subplots(1, 2, figsize=(11, 4))

trips = [manhattan(gen.uniform(0, W), gen.uniform(0, H),
                   gen.uniform(0, W), gen.uniform(0, H))
         for _ in range(20000)]
ax2[0].hist(trips, bins=60, color="#1f4e79", alpha=0.8)
ax2[0].axvline(avg_manhattan, color="crimson", ls="--", lw=1.6,
               label=f"mean = {avg_manhattan:.2f} km")
ax2[0].set_xlabel("trip length [km], Manhattan")
ax2[0].set_ylabel("count")
ax2[0].set_title("Trip length distribution")
ax2[0].legend(fontsize=9)

ax2[1].hist(stand_distances, bins=60, color="#d98324", alpha=0.85)
ax2[1].axvline(MAX_WALK_KM, color="crimson", ls="--", lw=1.6,
               label=f"walking threshold = {MAX_WALK_KM} km")
ax2[1].set_xlabel("distance to the nearest stand [km]")
ax2[1].set_ylabel("count")
ax2[1].set_title(f"Stand coverage: {100 * share_walkable:.0f} % within threshold")
ax2[1].legend(fontsize=9)

for a in ax2:
    a.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("turin_model_stats.png", dpi=130)
plt.show()
print("saved as turin_model_stats.png")


# The stand list, to paste into the simulator
print(f"\n# {len(STANDS)} stands, total capacity "
      f"{sum(s['cap'] for s in STANDS)} parking slots")
print("STANDS = [")
for s in STANDS:
    tag = f"  # {s['name']}" if s["name"] else ""
    print(f"    ({s['x']:.2f}, {s['y']:.2f}, {s['cap']}),{tag}")
print("]")