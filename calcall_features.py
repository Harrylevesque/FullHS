# TI-84 Plus CE Python: Full Calculator Suite (sys + math only)
# Notes:
# - Only uses sys and math.
# - ASCII UI, menu-driven.
# - Designed to run in constrained Python environments like TI-84 CE Python.
# - Features are implemented numerically where symbolic math would be required.
# - For RNG, a small LCG is used (no random module).

import sys
import math
import re

# ------------------------------
# Global State & Utilities
# ------------------------------

HISTORY = []  # calculator history

# Lightweight PRNG (LCG)
class LCG:
    def __init__(self, seed=123456789):
        self.m = 2 ** 31 - 1
        self.a = 48271
        self.c = 0
        self.state = seed % self.m

    def seed(self, s):
        self.state = s % self.m

    def rand(self):
        self.state = (self.a * self.state + self.c) % self.m
        return self.state

    def rand01(self):
        return float(self.rand()) / float(self.m)

    def randint(self, lo, hi):
        if hi < lo:
            lo, hi = hi, lo
        r = self.rand()
        return lo + int(r % (hi - lo + 1))

RNG = LCG(987654321)

# Safe evaluator allowing math functions only
_ALLOWED_MATH = {}
for _name in dir(math):
    if not _name.startswith("_"):
        _obj = getattr(math, _name)
        _ALLOWED_MATH[_name] = _obj

_ALLOWED_CONSTS = {
    'pi': math.pi,
    'e': math.e,
    'tau': math.tau if hasattr(math, 'tau') else 2*math.pi,
}

# ans memory
_ANS = 0.0

# Show step-by-step explanations with pauses after each step
SHOW_STEPS = True
STEP_BY_STEP_MODE = False  # New setting for detailed explanations

def step_print(msg, explain=None):
    if SHOW_STEPS:
        print(msg)
        if explain:
            print("Explanation:", explain)
        if STEP_BY_STEP_MODE:
            try:
                input("[Enter] to continue...")
            except Exception:
                pass


def safe_eval(expr):
    global _ANS
    env = {}
    env.update(_ALLOWED_MATH)
    env.update(_ALLOWED_CONSTS)
    env['ans'] = _ANS
    try:
        # Disable builtins for safety
        value = eval(expr, {'__builtins__': None}, env)
        # Store in ans if numeric
        if isinstance(value, (int, float)):
            _ANS = float(value)
        return value
    except Exception as ex:
        return str(ex)


def pause():
    try:
        _ = input("\n[Enter] to continue...")
    except Exception:
        pass


def ask_float(prompt, default=None):
    while True:
        s = input(prompt)
        if s.strip() == '' and default is not None:
            return float(default)
        try:
            return float(s)
        except Exception:
            print("Invalid number, try again.")


def ask_int(prompt, default=None):
    while True:
        s = input(prompt)
        if s.strip() == '' and default is not None:
            return int(default)
        try:
            return int(s)
        except Exception:
            print("Invalid integer, try again.")


def ask_choice(prompt, choices):
    # choices is list of (key, label)
    print(prompt)
    for k, label in choices:
        print("  {}. {}".format(k, label))
    while True:
        sel = input("Select: ").strip()
        for k, _ in choices:
            if sel == str(k):
                return sel
        print("Invalid choice.")


def ascii_line(title=None):
    if title:
        print("\n== {} ==".format(title))
    else:
        print("\n" + "=" * 32)


# ASCII plotting
# Draws y = f(x) over [xmin, xmax] on a grid of width x height.

def ascii_plot(func, xmin, xmax, width=60, height=20, ypad=0.1, title=None):
    if width < 10:
        width = 10
    if height < 5:
        height = 5
    xs = []
    ys = []
    for i in range(width):
        x = xmin + (xmax - xmin) * (i / float(width - 1))
        xs.append(x)
        try:
            y = func(x)
        except Exception:
            y = float('nan')
        ys.append(y)
    # Filter finite values
    yvals = [y for y in ys if isinstance(y, (int, float)) and y == y and y != float('inf') and y != float('-inf')]
    if len(yvals) == 0:
        print("No finite values to plot.")
        return
    ymin = min(yvals)
    ymax = max(yvals)
    if ymin == ymax:
        ymin -= 1
        ymax += 1
    yrange = ymax - ymin
    ymin -= yrange * ypad
    ymax += yrange * ypad
    grid = []
    for _ in range(height):
        grid.append([' '] * width)

    # axes positions
    y0_row = None
    if ymin < 0 and ymax > 0:
        y0_row = int((1 - (0 - ymin) / (ymax - ymin)) * (height - 1))
    x0_col = None
    if xmin < 0 and xmax > 0:
        x0_col = int((-xmin) / (xmax - xmin) * (width - 1))

    for i, y in enumerate(ys):
        if not isinstance(y, (int, float)):
            continue
        if y != y or y == float('inf') or y == float('-inf'):
            continue
        row = int((1 - (y - ymin) / (ymax - ymin)) * (height - 1))
        if 0 <= row < height:
            grid[row][i] = '*'

    # Draw axes
    if y0_row is not None and 0 <= y0_row < height:
        for c in range(width):
            if grid[y0_row][c] == ' ':
                grid[y0_row][c] = '-'
    if x0_col is not None and 0 <= x0_col < width:
        for r in range(height):
            if grid[r][x0_col] == ' ':
                grid[r][x0_col] = '|'
        if 0 <= y0_row < height and 0 <= x0_col < width:
            grid[y0_row][x0_col] = '+'

    if title:
        print(title)
    for row in grid:
        print(''.join(row))
    print("x in [{:.4g}, {:.4g}] y in [{:.4g}, {:.4g}]".format(xmin, xmax, ymin, ymax))


# General ASCII graph UI (expression-based)

def ascii_graph_general():
    ascii_line("ASCII Graph: y = f(x)")
    expr = input("Enter f(x): ").strip()
    xmin = ask_float("xmin: ", -10)
    xmax = ask_float("xmax: ", 10)
    if xmax == xmin:
        xmax = xmin + 1.0
    width = ask_int("width (10-120): ", 60)
    height = ask_int("height (5-40): ", 20)
    step_print("Plotting y = {} over [{}, {}] with grid {}x{}".format(expr, xmin, xmax, width, height))

    def f(x):
        # Evaluate expr with x available
        env = {}
        env.update(_ALLOWED_MATH)
        env.update(_ALLOWED_CONSTS)
        env['x'] = x
        try:
            return eval(expr, {'__builtins__': None}, env)
        except Exception:
            return float('nan')

    ascii_plot(f, xmin, xmax, width=width, height=height, title="y = {}".format(expr))


# ------------------------------
# Basic Calculator with History
# ------------------------------

def calculator_mode():
    ascii_line("Basic Calculator (type 'exit' to leave)")
    print("Tips: Use math functions like sin(x). Vars: ans, pi, e. Example: sin(pi/6) + 2^3")
    print("Note: Use ** for power; ^ is bitwise XOR in Python.")
    while True:
        expr = input("> ").strip()
        if expr.lower() in ['exit', 'quit', 'q']:
            break
        if expr == 'history':
            print("History:")
            for h in HISTORY:
                print(h)
            continue
        if expr == 'clear':
            HISTORY[:] = []
            print("History cleared.")
            continue
        if expr == 'help':
            print("Enter arithmetic expressions using math functions, e.g., sin(pi/3)+log(2)")
            continue
        if expr.replace(' ', '') == '':
            continue
        val = safe_eval(expr)
        HISTORY.append("{} => {}".format(expr, val))
        print(val)


# ------------------------------
# Utility
# ------------------------------

def unit_converter():
    while True:
        ascii_line("Unit Converter")
        print("1. Length (m, cm, mm, km, in, ft, yd, mi)")
        print("2. Mass (kg, g, lb, oz)")
        print("3. Volume (L, mL, gal, qt)")
        print("4. Time (s, min, hr, day)")
        print("5. Temperature (C, F, K)")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        if sel == '1':
            length_convert()
        elif sel == '2':
            mass_convert()
        elif sel == '3':
            volume_convert()
        elif sel == '4':
            time_convert()
        elif sel == '5':
            temp_convert()


def length_convert():
    print("Supported: m, cm, mm, km, in, ft, yd, mi")
    v = ask_float("Value: ")
    u1 = input("From unit: ").strip().lower()
    u2 = input("To unit: ").strip().lower()
    # convert to meters
    m = to_meters(v, u1)
    if m is None:
        print("Unknown unit.")
        return
    step_print("Convert {} {} to meters -> {} m".format(v, u1, m))
    out = from_meters(m, u2)
    if out is None:
        print("Unknown unit.")
        return
    step_print("Convert meters to {} -> {} {}".format(u2, out, u2))
    print("{} {} = {} {}".format(v, u1, out, u2))


def to_meters(v, u):
    if u == 'm':
        return v
    if u == 'cm':
        return v / 100.0
    if u == 'mm':
        return v / 1000.0
    if u == 'km':
        return v * 1000.0
    if u == 'in':
        return v * 0.0254
    if u == 'ft':
        return v * 0.3048
    if u == 'yd':
        return v * 0.9144
    if u == 'mi':
        return v * 1609.344
    return None


def from_meters(m, u):
    if u == 'm':
        return m
    if u == 'cm':
        return m * 100.0
    if u == 'mm':
        return m * 1000.0
    if u == 'km':
        return m / 1000.0
    if u == 'in':
        return m / 0.0254
    if u == 'ft':
        return m / 0.3048
    if u == 'yd':
        return m / 0.9144
    if u == 'mi':
        return m / 1609.344
    return None


def mass_convert():
    print("Supported: kg, g, lb, oz")
    v = ask_float("Value: ")
    u1 = input("From unit: ").strip().lower()
    u2 = input("To unit: ").strip().lower()
    kg = None
    if u1 == 'kg':
        kg = v
    elif u1 == 'g':
        kg = v / 1000.0
    elif u1 == 'lb':
        kg = v * 0.45359237
    elif u1 == 'oz':
        kg = v * 0.028349523125
    else:
        print("Unknown unit.")
        return
    step_print("Convert {} {} to kg -> {} kg".format(v, u1, kg))
    out = None
    if u2 == 'kg':
        out = kg
    elif u2 == 'g':
        out = kg * 1000.0
    elif u2 == 'lb':
        out = kg / 0.45359237
    elif u2 == 'oz':
        out = kg / 0.028349523125
    else:
        print("Unknown unit.")
        return
    step_print("Convert kg to {} -> {} {}".format(u2, out, u2))
    print("{} {} = {} {}".format(v, u1, out, u2))


def volume_convert():
    print("Supported: L, mL, gal, qt")
    v = ask_float("Value: ")
    u1 = input("From unit: ").strip().lower()
    u2 = input("To unit: ").strip().lower()
    L = None
    if u1 == 'l':
        L = v
    elif u1 == 'ml':
        L = v / 1000.0
    elif u1 == 'gal':
        L = v * 3.785411784
    elif u1 == 'qt':
        L = v * 0.946352946
    else:
        print("Unknown unit.")
        return
    step_print("Convert {} {} to liters -> {} L".format(v, u1, L))
    out = None
    if u2 == 'l':
        out = L
    elif u2 == 'ml':
        out = L * 1000.0
    elif u2 == 'gal':
        out = L / 3.785411784
    elif u2 == 'qt':
        out = L / 0.946352946
    else:
        print("Unknown unit.")
        return
    step_print("Convert liters to {} -> {} {}".format(u2, out, u2))
    print("{} {} = {} {}".format(v, u1, out, u2))


def time_convert():
    print("Supported: s, min, hr, day")
    v = ask_float("Value: ")
    u1 = input("From unit: ").strip().lower()
    u2 = input("To unit: ").strip().lower()
    s = None
    if u1 == 's':
        s = v
    elif u1 == 'min':
        s = v * 60.0
    elif u1 == 'hr':
        s = v * 3600.0
    elif u1 == 'day':
        s = v * 86400.0
    else:
        print("Unknown unit.")
        return
    step_print("Convert {} {} to seconds -> {} s".format(v, u1, s))
    out = None
    if u2 == 's':
        out = s
    elif u2 == 'min':
        out = s / 60.0
    elif u2 == 'hr':
        out = s / 3600.0
    elif u2 == 'day':
        out = s / 86400.0
    else:
        print("Unknown unit.")
        return
    step_print("Convert seconds to {} -> {} {}".format(u2, out, u2))
    print("{} {} = {} {}".format(v, u1, out, u2))


def temp_convert():
    print("Types: C, F, K")
    v = ask_float("Value: ")
    u1 = input("From: ").strip().upper()
    u2 = input("To: ").strip().upper()
    C = None
    if u1 == 'C':
        C = v
    elif u1 == 'F':
        C = (v - 32.0) * 5.0/9.0
    elif u1 == 'K':
        C = v - 273.15
    else:
        print("Unknown type.")
        return
    step_print("Convert {} {} to Celsius -> {} C".format(v, u1, C))
    out = None
    if u2 == 'C':
        out = C
    elif u2 == 'F':
        out = C * 9.0/5.0 + 32.0
    elif u2 == 'K':
        out = C + 273.15
    else:
        print("Unknown type.")
        return
    step_print("Convert Celsius to {} -> {} {}".format(u2, out, u2))
    print("{} {} = {} {}".format(v, u1, out, u2))


def rng_tools():
    while True:
        ascii_line("Random Tools (LCG)")
        print("1. Seed RNG")
        print("2. Random integer [a,b]")
        print("3. Random float [0,1)")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        elif sel == '1':
            s = ask_int("Seed: ")
            RNG.seed(s)
            print("Seeded.")
        elif sel == '2':
            a = ask_int("a: ")
            b = ask_int("b: ")
            print(RNG.randint(a, b))
        elif sel == '3':
            print(RNG.rand01())


# ------------------------------
# Algebra
# ------------------------------

def solve_linear():
    ascii_line("Solve ax + b = c")
    a = ask_float("a: ")
    b = ask_float("b: ")
    c = ask_float("c: ")
    step_print(f"Start: {a}x + {b} = {c}", "This is a standard linear equation in x.")
    if a == 0:
        if b == c:
            step_print(f"0·x + {b} = {c} -> 0·x = {c}-{b} = 0", "If a = 0 and b = c, any x is a solution.")
            print("Infinite solutions.")
        else:
            step_print(f"0·x + {b} = {c} -> contradiction ({b} ≠ {c})", "If a = 0 and b ≠ c, there is no solution.")
            print("No solution.")
        return
    rhs = c - b
    step_print(f"Subtract {b} from both sides: {a}x = {c} - {b} = {rhs}", "We isolate the term with x by moving b to the other side.")
    x = rhs / a
    step_print(f"Divide both sides by {a}: x = {rhs}/{a} = {x}", "Dividing by a gives the value of x.")
    print(f"x = {x}")


def solve_inequality():
    ascii_line("Solve ax + b <(=)> c")
    a = ask_float("a: ")
    b = ask_float("b: ")
    c = ask_float("c: ")
    print("Choose relation:")
    print("1. <  2. <=  3. >  4. >=")
    rel = input("rel: ")
    rhs = c - b
    step_print("Start: {}x + {} ? {}".format(a, b, c))
    step_print("Subtract {}: {}x ? {} - {} = {}".format(b, a, c, b, rhs))
    if a == 0:
        print("a=0 -> {} {} {}".format(b, ['<','<=','>','>='][int(rel)-1] if rel in ['1','2','3','4'] else '?', c))
        return
    x_boundary = rhs / a
    flip = a < 0
    if flip:
        step_print("Divide by {} (<0): flip inequality. Boundary x = ({})/{} = {}".format(a, rhs, a, x_boundary))
    else:
        step_print("Divide by {} (>0): keep inequality. Boundary x = ({})/{} = {}".format(a, rhs, a, x_boundary))
    if rel == '1':
        ans = "x {} {}".format('>' if flip else '<', x_boundary)
    elif rel == '2':
        ans = "x {} {}".format('>=' if flip else '<=', x_boundary)
    elif rel == '3':
        ans = "x {} {}".format('<' if flip else '>', x_boundary)
    elif rel == '4':
        ans = "x {} {}".format('<=' if flip else '>=', x_boundary)
    else:
        ans = "Unknown relation"
    print(ans)


def solve_system_2x2():
    ascii_line("Solve 2x2: a1 x + b1 y = c1; a2 x + b2 y = c2")
    a1 = ask_float("a1: ")
    b1 = ask_float("b1: ")
    c1 = ask_float("c1: ")
    a2 = ask_float("a2: ")
    b2 = ask_float("b2: ")
    c2 = ask_float("c2: ")
    step_print("System:\n{}x + {}y = {}\n{}x + {}y = {}".format(a1, b1, c1, a2, b2, c2))
    det = a1*b2 - a2*b1
    step_print("Determinant Δ = a1·b2 - a2·b1 = {}·{} - {}·{} = {}".format(a1,b2,a2,b1,det))
    if det == 0:
        print("No unique solution.")
        return
    dx = c1*b2 - c2*b1
    dy = a1*c2 - a2*c1
    step_print("Δx = c1·b2 - c2·b1 = {}·{} - {}·{} = {}".format(c1,b2,c2,b1,dx))
    step_print("Δy = a1·c2 - a2·c1 = {}·{} - {}·{} = {}".format(a1,c2,a2,c1,dy))
    x = dx / det
    y = dy / det
    step_print("x = Δx/Δ = {}/{} = {}".format(dx, det, x))
    step_print("y = Δy/Δ = {}/{} = {}".format(dy, det, y))
    print("x = {}\ny = {}".format(x, y))


# New: Quadratic solver with factoring attempt and steps

def solve_quadratic():
    ascii_line("Solve ax^2 + bx + c = 0")
    a = ask_float("a: ")
    b = ask_float("b: ")
    c = ask_float("c: ")
    step_print("Start: {}x^2 + {}x + {} = 0".format(a, b, c))
    if a == 0:
        step_print("a=0 -> reduces to linear equation {}x + {} = 0".format(b, c))
        if b == 0:
            print("No unique solution." if c != 0 else "Infinite solutions.")
            return
        x = -c / b
        step_print("x = -c/b = -{}/{} = {}".format(c, b, x))
        print("x = {}".format(x))
        return
    # Discriminant
    D = b*b - 4*a*c
    step_print("Discriminant Δ = b^2 - 4ac = {}^2 - 4·{}·{} = {}".format(b, a, c, D))
    if D > 0:
        sqrtD = math.sqrt(D)
        step_print("Δ > 0 -> two real roots. √Δ = {}".format(sqrtD))
    elif D == 0:
        sqrtD = 0.0
        step_print("Δ = 0 -> one repeated real root.")
    else:
        sqrtD = math.sqrt(-D)
        step_print("Δ < 0 -> complex roots. √(-Δ) = {}".format(sqrtD))
    denom = 2*a
    if D >= 0:
        x1 = (-b + (math.sqrt(D) if D >= 0 else 0.0)) / denom
        x2 = (-b - (math.sqrt(D) if D >= 0 else 0.0)) / denom
        step_print("x = (-b ± √Δ) / (2a) = (-{} ± {})/({})".format(b, math.sqrt(D) if D>=0 else 0.0, denom))
        if D == 0:
            print("x = {}".format(x1))
        else:
            print("x1 = {}\nx2 = {}".format(x1, x2))
    else:
        # complex roots shown as a ± bi numerically
        real = -b / denom
        imag = sqrtD / denom
        step_print("x = (-b ± i√(-Δ)) / (2a) -> real part = -b/(2a) = -{}/{} = {}; imag part = √(-Δ)/(2a) = {}/{} = {}".format(b, denom, real, sqrtD, denom, imag))
        print("x1 = {} + {}i".format(real, imag))
        print("x2 = {} - {}i".format(real, imag))
    # Attempt simple factoring over integers if coefficients are near-integers
    def near_int(z):
        return abs(z - round(z)) < 1e-9
    if near_int(a) and near_int(b) and near_int(c) and a != 0:
        A = int(round(a)); B = int(round(b)); C = int(round(c))
        step_print("Attempt integer factoring: {}x^2 + {}x + {}".format(A, B, C))
        # Try factoring by splitting middle term for ax^2+bx+c
        ac = A*C
        found = False
        for m in range(-abs(ac), abs(ac)+1):
            if m == 0 or ac % m != 0:
                continue
            n = ac // m
            if m + n == B:
                # Factor grouping
                # A x^2 + m x + n x + C = x(Ax + m) + 1(n x + C) ... need more robust grouping
                # Use pairs based on gcd; on TI constraints, just show factor pair
                step_print("Found integers m={}, n={} with m+n=b and m·n=ac".format(m, n))
                found = True
                break
        if not found:
            step_print("No simple integer factoring found.")


def algebra_solver():
    ascii_line("Algebra Solver")
    print("Enter an equation in one variable (e.g., 2*x + 3 = 7)")
    eq = input("Equation: ").replace('^', '**')
    if '=' not in eq:
        print("Please enter an equation with '='.")
        return
    left, right = eq.split('=', 1)
    var = 'x'  # Only supports x for now
    try:
        # Move all terms to left: left - right = 0
        expr = f"({left}) - ({right})"
        # Try to find root numerically
        def f(x):
            env = dict(_ALLOWED_MATH)
            env.update(_ALLOWED_CONSTS)
            env[var] = x
            return eval(expr, {'__builtins__': None}, env)
        # Use bisection method
        a, b = -1e3, 1e3
        fa, fb = f(a), f(b)
        if fa * fb > 0:
            print("Cannot find solution in [-1000, 1000]. Try a different equation or variable range.")
            return
        for _ in range(100):
            m = (a + b) / 2.0
            fm = f(m)
            if abs(fm) < 1e-6:
                print(f"x ≈ {m}")
                return
            if fa * fm < 0:
                b, fb = m, fm
            else:
                a, fa = m, fm
        print(f"x ≈ {(a + b) / 2.0} (approximate)")
    except Exception as ex:
        print("Error solving equation:", ex)


def algebra_simplifier():
    ascii_line("Algebra Simplifier")
    print("Enter an expression to simplify (e.g., 2*x + 3*x - 5)")
    expr = input("Expression: ")
    # Replace ^ with ** for powers
    expr = expr.replace('^', '**')
    # Replace implicit multiplication (e.g., 2x -> 2*x)
    expr = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr)
    expr = re.sub(r'([a-zA-Z])(\d)', r'\1*\2', expr)
    expr = expr.replace(' ', '')
    var = 'x'
    try:
        # Try to combine like terms for linear expressions
        # Only supports expressions like ax + bx + c
        # Extract coefficients for x and constant
        terms = re.findall(r'([+-]?\d*\.?\d*)\*?x', expr)
        consts = re.findall(r'([+-]?\d*\.?\d+)(?![a-zA-Z])', expr)
        coeff = sum(float(t) if t not in ['', '+', '-'] else (1.0 if t in ['+', ''] else -1.0) for t in terms)
        const = sum(float(c) for c in consts)
        if coeff != 0 and const != 0:
            print(f"Simplified: {coeff}*x + {const}")
        elif coeff != 0:
            print(f"Simplified: {coeff}*x")
        elif const != 0:
            print(f"Simplified: {const}")
        else:
            print("Simplified: 0")
    except Exception as ex:
        print("Error simplifying expression:", ex)


# Add to algebra menu

def algebra_menu():
    while True:
        ascii_line("Algebra")
        print("1. Solve linear equation (ax + b = c)")
        print("2. Solve inequality (ax + b <(=)> c)")
        print("3. Solve system of 2 linear equations (2x2)")
        print("4. Solve quadratic (ax^2 + bx + c = 0)")
        print("5. Algebra solver (general)")
        print("6. Algebra simplifier")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        elif sel == '1':
            solve_linear()
        elif sel == '2':
            solve_inequality()
        elif sel == '3':
            solve_system_2x2()
        elif sel == '4':
            solve_quadratic()
        elif sel == '5':
            algebra_solver()
        elif sel == '6':
            algebra_simplifier()
        else:
            print("Invalid selection.")


# ------------------------------
# Geometry
# ------------------------------

def geometry_menu():
    while True:
        ascii_line("Geometry")
        print("1. Pythagorean theorem")
        print("2. Area & perimeter (2D)")
        print("3. Distance / Midpoint / Slope")
        print("4. Area & volume (3D)")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        elif sel == '1':
            pythagorean_solver()
        elif sel == '2':
            area_perimeter_2d()
        elif sel == '3':
            distance_midpoint_slope()
        elif sel == '4':
            area_volume_3d()
        else:
            print("Invalid selection.")


def pythagorean_solver():
    ascii_line("Pythagorean Theorem (a^2 + b^2 = c^2)")
    print("Solve for: 1) a  2) b  3) c")
    sel = input("Select: ")
    if sel == '3':
        a = ask_float("a: ")
        b = ask_float("b: ")
        step_print("c = sqrt(a^2 + b^2) = sqrt({}^2 + {}^2)".format(a, b))
        c = math.sqrt(a*a + b*b)
        print("c = {}".format(c))
    elif sel == '1':
        b = ask_float("b: ")
        c = ask_float("c: ")
        if c < b:
            print("Invalid: c must be >= b.")
            return
        step_print("a = sqrt(c^2 - b^2) = sqrt({}^2 - {}^2)".format(c, b))
        a = math.sqrt(max(0.0, c*c - b*b))
        print("a = {}".format(a))
    elif sel == '2':
        a = ask_float("a: ")
        c = ask_float("c: ")
        if c < a:
            print("Invalid: c must be >= a.")
            return
        step_print("b = sqrt(c^2 - a^2) = sqrt({}^2 - {}^2)".format(c, a))
        b = math.sqrt(max(0.0, c*c - a*a))
        print("b = {}".format(b))
    else:
        print("Invalid selection.")
        return
    # ASCII right triangle
    print("\n  |\\")
    print("  | \\")
    print("b |  \\ c")
    print("  |   \\")
    print("  |____\\")
    print("     a\n")


def area_perimeter_2d():
    while True:
        ascii_line("2D Shapes")
        print("1. Rectangle")
        print("2. Triangle (base & height)")
        print("3. Circle")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        if sel == '1':
            w = ask_float("width: ")
            h = ask_float("height: ")
            A = w*h
            P = 2*(w+h)
            step_print("Rectangle: A = w·h = {}·{} = {}; P = 2(w+h) = 2({}+{}) = {}".format(w,h,A,w,h,P))
            print("Area = {}\nPerimeter = {}".format(A,P))
        elif sel == '2':
            b = ask_float("base: ")
            h = ask_float("height: ")
            A = 0.5*b*h
            step_print("Triangle: A = 1/2·b·h = 0.5·{}·{} = {}".format(b,h,A))
            print("Area = {}".format(A))
        elif sel == '3':
            r = ask_float("radius: ")
            A = math.pi*r*r
            C = 2*math.pi*r
            step_print("Circle: A = πr^2 = π·{}^2 = {}; C = 2πr = 2π·{} = {}".format(r,A,r,C))
            print("Area = {}\nCircumference = {}".format(A,C))
        else:
            print("Invalid selection.")


def distance_midpoint_slope():
    ascii_line("Distance / Midpoint / Slope")
    x1 = ask_float("x1: ")
    y1 = ask_float("y1: ")
    x2 = ask_float("x2: ")
    y2 = ask_float("y2: ")
    dx = x2 - x1
    dy = y2 - y1
    step_print("dx = x2-x1 = {}-{} = {}; dy = y2-y1 = {}-{} = {}".format(x2,x1,dx,y2,y1,dy))
    dist = math.sqrt(dx*dx + dy*dy)
    step_print("distance = sqrt(dx^2 + dy^2) = sqrt({}^2 + {}^2) = {}".format(dx,dy,dist))
    mx = (x1+x2)/2.0
    my = (y1+y2)/2.0
    step_print("midpoint = ((x1+x2)/2, (y1+y2)/2) = (({}+{})/2, ({}+{})/2) = ({},{})".format(x1,x2,y1,y2,mx,my))
    print("Distance = {}".format(dist))
    print("Midpoint = ({}, {})".format(mx, my))
    if dx == 0:
        print("Slope = undefined (vertical line)")
    else:
        m = dy/dx
        step_print("slope m = dy/dx = {}/{} = {}".format(dy, dx, m))
        print("Slope = {}".format(m))


def area_volume_3d():
    while True:
        ascii_line("3D Shapes")
        print("1. Cube")
        print("2. Rectangular Prism")
        print("3. Sphere")
        print("4. Cylinder")
        print("5. Cone")
        print("6. Pyramid (rectangular base)")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        if sel == '1':
            a = ask_float("Edge length: ")
            S = 6 * a * a
            V = a ** 3
            step_print(f"Cube Surface Area: 6·a² = 6·{a}² = {S}", "A cube has 6 faces, each a².")
            step_print(f"Cube Volume: a³ = {a}³ = {V}", "Volume is edge cubed.")
            print(f"Surface Area = {S}\nVolume = {V}")
        elif sel == '2':
            l = ask_float("Length: ")
            w = ask_float("Width: ")
            h = ask_float("Height: ")
            S = 2 * (l*w + l*h + w*h)
            V = l * w * h
            step_print(f"Prism Surface Area: 2(lw + lh + wh) = 2({l}·{w} + {l}·{h} + {w}·{h}) = {S}", "Sum areas of all faces.")
            step_print(f"Prism Volume: l·w·h = {l}·{w}·{h} = {V}", "Volume is product of dimensions.")
            print(f"Surface Area = {S}\nVolume = {V}")
        elif sel == '3':
            r = ask_float("Radius: ")
            S = 4 * math.pi * r * r
            V = (4/3) * math.pi * r ** 3
            step_print(f"Sphere Surface Area: 4πr² = 4π·{r}² = {S}", "Surface area covers the whole sphere.")
            step_print(f"Sphere Volume: (4/3)πr³ = (4/3)π·{r}³ = {V}", "Volume is proportional to r³.")
            print(f"Surface Area = {S}\nVolume = {V}")
        elif sel == '4':
            r = ask_float("Radius: ")
            h = ask_float("Height: ")
            S = 2 * math.pi * r * (r + h)
            V = math.pi * r * r * h
            step_print(f"Cylinder Surface Area: 2πr(r+h) = 2π·{r}({r}+{h}) = {S}", "Area = sides + top/bottom.")
            step_print(f"Cylinder Volume: πr²h = π·{r}²·{h} = {V}", "Volume = base area × height.")
            print(f"Surface Area = {S}\nVolume = {V}")
        elif sel == '5':
            r = ask_float("Radius: ")
            h = ask_float("Height: ")
            S = math.pi * r * (r + math.sqrt(h*h + r*r))
            V = (1/3) * math.pi * r * r * h
            step_print(f"Cone Surface Area: πr(r + sqrt(h² + r²)) = π·{r}({r} + sqrt({h}² + {r}²)) = {S}", "Area = base + slant.")
            step_print(f"Cone Volume: (1/3)πr²h = (1/3)π·{r}²·{h} = {V}", "Volume = 1/3 base × height.")
            print(f"Surface Area = {S}\nVolume = {V}")
        elif sel == '6':
            l = ask_float("Base length: ")
            w = ask_float("Base width: ")
            h = ask_float("Height: ")
            S = l*w + l*math.sqrt((w/2)**2 + h**2) + w*math.sqrt((l/2)**2 + h**2)
            V = (1/3) * l * w * h
            step_print(f"Pyramid Surface Area: base + sides = {S}", "Area = base + 4 triangles.")
            step_print(f"Pyramid Volume: (1/3)·l·w·h = (1/3)·{l}·{w}·{h} = {V}", "Volume = 1/3 base × height.")
            print(f"Surface Area = {S}\nVolume = {V}")
        else:
            print("Invalid selection.")


# ------------------------------
# Statistics & Probability
# ------------------------------

def stats_menu():
    while True:
        ascii_line("Statistics & Probability")
        print("1. One-variable stats")
        print("2. Binomial PMF")
        print("3. Normal CDF (approx)")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        elif sel == '1':
            one_var_stats()
        elif sel == '2':
            binomial_pmf()
        elif sel == '3':
            normal_cdf_tool()
        else:
            print("Invalid selection.")


def _parse_float_list(line):
    # Accept comma or space separated
    items = []
    cur = ''
    for ch in line:
        if ch in ', ': 
            if cur.strip() != '':
                try:
                    items.append(float(cur))
                except Exception:
                    pass
                cur = ''
        else:
            cur += ch
    if cur.strip() != '':
        try:
            items.append(float(cur))
        except Exception:
            pass
    return items


def one_var_stats():
    ascii_line("One-variable stats")
    print("Enter data values separated by commas or spaces.")
    line = input("data: ")
    xs = _parse_float_list(line)
    if len(xs) == 0:
        print("No data.")
        return
    n = len(xs)
    step_print("n = {}".format(n))
    s = 0.0
    for v in xs:
        s += v
    mean = s / n
    step_print("mean = (sum x)/n = {}/{} = {}".format(s, n, mean))
    xs_sorted = xs[:]
    # simple bubble sort to avoid relying on CPython timsort specifics
    for i in range(len(xs_sorted)):
        for j in range(0, len(xs_sorted)-i-1):
            if xs_sorted[j] > xs_sorted[j+1]:
                xs_sorted[j], xs_sorted[j+1] = xs_sorted[j+1], xs_sorted[j]
    if n % 2 == 1:
        median = xs_sorted[n//2]
    else:
        median = 0.5*(xs_sorted[n//2 - 1] + xs_sorted[n//2])
    step_print("median from sorted data: {}".format(xs_sorted))
    # mode (first most frequent)
    best_val = xs_sorted[0]
    best_cnt = 1
    curr_val = xs_sorted[0]
    curr_cnt = 1
    for i in range(1, n):
        if xs_sorted[i] == curr_val:
            curr_cnt += 1
        else:
            if curr_cnt > best_cnt:
                best_cnt = curr_cnt
                best_val = curr_val
            curr_val = xs_sorted[i]
            curr_cnt = 1
    if curr_cnt > best_cnt:
        best_cnt = curr_cnt
        best_val = curr_val
    mode = best_val
    step_print("mode is the most frequent value -> {} (count {})".format(mode, best_cnt))
    # variance & std
    var_pop = 0.0
    for v in xs:
        var_pop += (v - mean)*(v - mean)
    var_pop /= n
    std_pop = math.sqrt(var_pop)
    step_print("population variance = (1/n) Σ(x-mean)^2 = {}".format(var_pop))
    if n > 1:
        var_samp = var_pop * n / (n-1)
        std_samp = math.sqrt(var_samp)
    else:
        var_samp = float('nan')
        std_samp = float('nan')
    print("n = {}\nmean = {}\nmedian = {}\nmode = {}\nvar(pop) = {}\nstd(pop) = {}\nvar(sample) = {}\nstd(sample) = {}".format(n, mean, median, mode, var_pop, std_pop, var_samp, std_samp))


def _fact(n):
    f = 1
    i = 2
    while i <= n:
        f *= i
        i += 1
    return f


def _comb(n, k):
    if k < 0 or k > n:
        return 0
    # compute nCk safely
    k = k if k <= n - k else n - k
    num = 1
    den = 1
    i = 1
    while i <= k:
        num *= (n - k + i)
        den *= i
        i += 1
    return num / float(den)


def binomial_pmf():
    ascii_line("Binomial PMF: P(X=k)")
    n = ask_int("n (trials): ")
    k = ask_int("k (successes): ")
    p = ask_float("p (success prob): ")
    c = _comb(n, k)
    pmf = c * (p**k) * ((1-p)**(n-k))
    step_print("C(n,k) = {}; p^k = {}; (1-p)^(n-k) = {}".format(c, p**k, (1-p)**(n-k)))
    print("P(X={} ) = {}".format(k, pmf))


def normal_cdf_tool():
    ascii_line("Normal CDF approx via erf")
    x = ask_float("x: ")
    mu = ask_float("mean μ: ", 0.0)
    sigma = ask_float("std σ (>0): ", 1.0)
    if sigma <= 0:
        print("σ must be > 0")
        return
    z = (x - mu) / (sigma * math.sqrt(2.0))
    cdf = 0.5 * (1.0 + math.erf(z))
    step_print("z = (x-μ)/(σ√2) = ({}-{})/({}√2) = {}; CDF ≈ 0.5(1+erf(z))".format(x, mu, sigma, z))
    print("Φ((x-μ)/σ) at x={} ≈ {}".format(x, cdf))


# ------------------------------
# Calculus
# ------------------------------

def calculus_menu():
    while True:
        ascii_line("Calculus")
        print("1. Limit (numeric)")
        print("2. Derivative at a point (numeric)")
        print("3. Integral (trapezoidal rule)")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        elif sel == '1':
            limit_numeric()
        elif sel == '2':
            derivative_numeric()
        elif sel == '3':
            integral_trapezoid()
        else:
            print("Invalid selection.")


def _make_expr_func(expr):
    def f(x):
        env = {}
        env.update(_ALLOWED_MATH)
        env.update(_ALLOWED_CONSTS)
        env['x'] = x
        try:
            return eval(expr, {'__builtins__': None}, env)
        except Exception:
            return float('nan')
    return f


def limit_numeric():
    ascii_line("Numeric limit of f(x) at x=a")
    expr = input("f(x): ")
    a = ask_float("a: ")
    f = _make_expr_func(expr)
    # probe sequence
    hs = [1.0, 0.5, 0.25, 0.125, 0.0625]
    left_vals = []
    right_vals = []
    for h in hs:
        left_vals.append(f(a - h))
        right_vals.append(f(a + h))
    step_print("Left approach values: {}".format(left_vals))
    step_print("Right approach values: {}".format(right_vals))
    L = left_vals[-1]
    R = right_vals[-1]
    print("Left limit ≈ {}\nRight limit ≈ {}".format(L, R))
    if L == L and R == R and abs(L - R) < 1e-6:
        print("Limit ≈ {}".format((L+R)/2.0))
    else:
        print("Limits differ or are undefined numerically.")


def derivative_numeric():
    ascii_line("Numeric derivative f'(a)")
    expr = input("f(x): ")
    a = ask_float("a: ")
    h = ask_float("h (step, small): ", 1e-4)
    f = _make_expr_func(expr)
    # central difference
    fa1 = f(a + h)
    fa2 = f(a - h)
    d = (fa1 - fa2) / (2.0*h)
    step_print("f(a+h) = f({}+{}) = {}; f(a-h) = f({}-{}) = {}".format(a,h,fa1,a,h,fa2))
    step_print("f'(a) ≈ (f(a+h)-f(a-h))/(2h) = ({} - {})/(2·{})".format(fa1, fa2, h))
    print("f'({}) ≈ {}".format(a, d))


def integral_trapezoid():
    ascii_line("Integral by trapezoidal rule")
    expr = input("f(x): ")
    a = ask_float("a: ")
    b = ask_float("b: ")
    n = ask_int("n (subintervals): ", 100)
    if n <= 0:
        print("n must be > 0")
        return
    f = _make_expr_func(expr)
    h = (b - a) / float(n)
    s = 0.5*(f(a) + f(b))
    i = 1
    while i < n:
        s += f(a + i*h)
        i += 1
    I = h * s
    step_print("h = (b-a)/n = ({}-{})/{} = {}; sum = {}; integral ≈ h·sum = {}".format(b,a,n,h,s,I))
    print("∫_{}^{} f(x) dx ≈ {}".format(a, b, I))


# ------------------------------
# Menu System
# ------------------------------

def main_menu():
    while True:
        ascii_line("Calculator Suite")
        print("1. Basic calculator")
        print("2. Unit converter")
        print("3. ASCII graph (general)")
        print("4. Random tools")
        print("5. Algebra")
        print("6. Geometry")
        print("7. Statistics")
        print("8. Calculus")
        print("9. Utility")
        print("0. Exit")
        sel = input("Select: ")
        if sel == '0':
            break
        elif sel == '1':
            calculator_mode()
        elif sel == '2':
            unit_converter()
        elif sel == '3':
            ascii_graph_general()
        elif sel == '4':
            rng_tools()
        elif sel == '5':
            algebra_menu()
        elif sel == '6':
            geometry_menu()
        elif sel == '7':
            stats_menu()
        elif sel == '8':
            calculus_menu()
        elif sel == '9':
            utility_menu()
        else:
            print("Invalid selection.")


def utility_menu():
    global SHOW_STEPS, STEP_BY_STEP_MODE
    while True:
        ascii_line("Utility")
        print("1. Unit converter")
        print("2. ASCII graph (general)")
        print("3. Random tools")
        print("4. Basic calculator (history)")
        print("5. Toggle step-by-step ({} )".format('On' if SHOW_STEPS else 'Off'))
        print("6. Toggle detailed step-by-step mode ({} )".format('On' if STEP_BY_STEP_MODE else 'Off'))
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        elif sel == '1':
            unit_converter()
        elif sel == '2':
            ascii_graph_general()
        elif sel == '3':
            rng_tools()
        elif sel == '4':
            calculator_mode()
        elif sel == '5':
            SHOW_STEPS = not SHOW_STEPS
            print("Step-by-step is now {}".format('On' if SHOW_STEPS else 'Off'))
        elif sel == '6':
            STEP_BY_STEP_MODE = not STEP_BY_STEP_MODE
            print("Detailed step-by-step mode is now {}".format('On' if STEP_BY_STEP_MODE else 'Off'))
        else:
            print("Invalid selection.")


def algebra_menu():
    while True:
        ascii_line("Algebra")
        print("1. Solve linear equation (ax + b = c)")
        print("2. Solve inequality (ax + b <(=)> c)")
        print("3. Solve system of 2 linear equations (2x2)")
        print("4. Solve quadratic (ax^2 + bx + c = 0)")
        print("5. Algebra solver (general)")
        print("6. Algebra simplifier")
        print("0. Back")
        sel = input("Select: ")
        if sel == '0':
            return
        elif sel == '1':
            solve_linear()
        elif sel == '2':
            solve_inequality()
        elif sel == '3':
            solve_system_2x2()
        elif sel == '4':
            solve_quadratic()
        elif sel == '5':
            algebra_solver()
        elif sel == '6':
            algebra_simplifier()
        else:
            print("Invalid selection.")


# ------------------------------
# Run
# ------------------------------

main_menu()

print("Thanks for using the Calculator Suite!")
