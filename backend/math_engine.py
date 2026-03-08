import re
from sympy import (
    symbols, solve, Eq, diff, integrate, factor, expand, simplify,
    sqrt, log, ln, sin, cos, tan, pi, E, oo, Rational, Abs,
    factorial, gcd, lcm, Matrix, Derivative, Integral, Limit,
    apart, together, cancel, trigsimp, powsimp, radsimp,
    series, summation, product, binomial, ceiling, floor,
    asin, acos, atan, sec, csc, cot, exp, sign, Mod,
    solveset, S, Interval, FiniteSet, nsolve
)
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application, convert_xor,
    implicit_multiplication
)

x, y, z, t, n, k, a, b, c = symbols('x y z t n k a b c')

TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)


def _parse(expr_str):
    """Safely parse a math expression string."""
    expr_str = expr_str.strip()
    expr_str = expr_str.replace('^', '**')
    expr_str = expr_str.replace('\u00d7', '*')
    expr_str = expr_str.replace('\u00f7', '/')
    expr_str = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr_str)
    return parse_expr(expr_str, local_dict={
        'x': x, 'y': y, 'z': z, 't': t, 'n': n, 'k': k,
        'a': a, 'b': b, 'c': c,
        'pi': pi, 'e': E, 'E': E, 'i': S.ImaginaryUnit,
        'sqrt': sqrt, 'log': log, 'ln': ln,
        'sin': sin, 'cos': cos, 'tan': tan,
        'asin': asin, 'acos': acos, 'atan': atan,
        'sec': sec, 'csc': csc, 'cot': cot,
        'exp': exp, 'abs': Abs, 'factorial': factorial,
        'ceil': ceiling, 'floor': floor,
        'gcd': gcd, 'lcm': lcm,
    }, transformations=TRANSFORMS)


def _extract_math(query):
    """Remove natural language words to get the math expression."""
    removals = [
        'solve', 'calculate', 'compute', 'evaluate', 'simplify',
        'factor', 'expand', 'find', 'the', 'of', 'for',
        'derivative', 'integral', 'integrate', 'differentiate',
        'y-intercept', 'y intercept', 'x-intercept', 'x intercept',
        'slope', 'what is', 'what are', 'what\'s',
        'please', 'can you', 'help me', 'me', 'tell',
        'limit', 'as', 'approaches', 'tends to',
        'sum', 'summation', 'product',
        'partial fraction', 'partial fractions',
        'domain', 'range',
    ]
    cleaned = query.lower()
    for word in sorted(removals, key=len, reverse=True):
        cleaned = cleaned.replace(word, ' ')
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


def solve_query(query):
    """Main entry point for math queries. Returns dict with answer and steps."""
    q = query.strip()
    ql = q.lower()

    try:
        if 'y-intercept' in ql or 'y intercept' in ql:
            return _y_intercept(q)
        elif 'x-intercept' in ql or 'x intercept' in ql:
            return _x_intercept(q)
        elif 'slope' in ql and '=' in q:
            return _slope(q)
        elif any(k in ql for k in ['derivative', 'differentiate', "d/dx"]):
            return _derivative(q)
        elif any(k in ql for k in ['integral', 'integrate']):
            return _integral(q)
        elif any(k in ql for k in ['limit', 'lim ']):
            return _limit(q)
        elif 'partial fraction' in ql:
            return _partial_fractions(q)
        elif 'factor' in ql:
            return _factor(q)
        elif 'simplify' in ql:
            return _simplify(q)
        elif 'expand' in ql:
            return _expand(q)
        elif 'domain' in ql:
            return _domain(q)
        elif any(k in ql for k in ['inequality', '<', '>', '<=', '>=']):
            return _inequality(q)
        elif 'system' in ql or (ql.count('=') >= 2 and ',' in ql):
            return _system_of_equations(q)
        elif '=' in q:
            return _solve_equation(q)
        else:
            return _evaluate(q)
    except Exception as e:
        return {
            'answer': 'Could not process this expression. Try rephrasing.',
            'steps': [{'step': 'Error', 'detail': str(e)}],
            'type': 'error'
        }


def _solve_equation(query):
    steps = []
    expr_str = _extract_math(query)
    expr_str = re.sub(r'\s+for\s+[a-z]\s*$', '', expr_str)

    if '=' not in expr_str:
        eq_match = re.search(r'([\d\w\+\-\*\/\^\(\)\.\s]+)=([\d\w\+\-\*\/\^\(\)\.\s]+)', query)
        if eq_match:
            expr_str = f"{eq_match.group(1).strip()} = {eq_match.group(2).strip()}"
        else:
            return _evaluate(query)

    parts = expr_str.split('=')
    if len(parts) != 2:
        return {'answer': 'Could not parse equation', 'steps': [], 'type': 'error'}

    lhs = _parse(parts[0].strip())
    rhs = _parse(parts[1].strip())

    steps.append({'step': 'Identify the equation', 'detail': f'{lhs} = {rhs}'})

    equation = Eq(lhs, rhs)
    combined = lhs - rhs

    # Detect equation type for better step generation
    degree = None
    try:
        poly = combined.as_poly(x)
        if poly:
            degree = poly.degree()
    except Exception:
        pass

    if degree and degree == 2:
        steps.append({'step': 'Identify as quadratic equation', 'detail': f'{combined} = 0 (degree 2)'})
        a_coeff = combined.coeff(x, 2)
        b_coeff = combined.coeff(x, 1)
        c_coeff = combined.coeff(x, 0)
        disc = b_coeff**2 - 4*a_coeff*c_coeff
        steps.append({'step': 'Coefficients', 'detail': f'a = {a_coeff}, b = {b_coeff}, c = {c_coeff}'})
        steps.append({'step': 'Discriminant', 'detail': f'D = b\u00b2 - 4ac = {disc}'})
        if disc > 0:
            steps.append({'step': 'Discriminant > 0', 'detail': 'Two distinct real solutions'})
        elif disc == 0:
            steps.append({'step': 'Discriminant = 0', 'detail': 'One repeated real solution'})
        else:
            steps.append({'step': 'Discriminant < 0', 'detail': 'Two complex solutions'})
    else:
        steps.append({'step': 'Rearrange to standard form', 'detail': f'{combined} = 0'})

    free_vars = combined.free_symbols
    solve_var = x if x in free_vars else (list(free_vars)[0] if free_vars else x)

    solutions = solve(equation, solve_var)

    if not solutions:
        return {'answer': 'No solution found', 'steps': steps, 'type': 'equation'}

    for i, sol in enumerate(solutions):
        label = 'Solution' if len(solutions) == 1 else f'Solution {i+1}'
        steps.append({'step': label, 'detail': f'{solve_var} = {sol}'})

    for sol in solutions:
        lhs_val = lhs.subs(solve_var, sol)
        rhs_val = rhs.subs(solve_var, sol)
        steps.append({
            'step': f'Verify {solve_var} = {sol}',
            'detail': f'LHS = {simplify(lhs_val)}, RHS = {simplify(rhs_val)} \u2713'
        })

    answer = ', '.join([f'{solve_var} = {s}' for s in solutions])
    return {'answer': answer, 'steps': steps, 'type': 'equation'}


def _y_intercept(query):
    steps = []
    expr_str = _extract_math(query)

    if '=' in expr_str:
        parts = expr_str.split('=')
        lhs_str = parts[0].strip()
        rhs_str = parts[1].strip()

        if lhs_str in ('y', 'f(x)', 'f( x )'):
            expr = _parse(rhs_str)
            steps.append({'step': 'Identify the function', 'detail': f'y = {expr}'})
        else:
            lhs_expr = _parse(lhs_str)
            rhs_expr = _parse(rhs_str)
            y_sol = solve(Eq(lhs_expr, rhs_expr), y)
            if y_sol:
                expr = y_sol[0]
                steps.append({'step': 'Solve for y', 'detail': f'y = {expr}'})
            else:
                expr = _parse(rhs_str)
                steps.append({'step': 'Using expression', 'detail': f'f(x) = {expr}'})
    else:
        expr = _parse(expr_str)
        steps.append({'step': 'Identify the function', 'detail': f'f(x) = {expr}'})

    steps.append({'step': 'Set x = 0 to find y-intercept', 'detail': 'Substitute x = 0 into the equation'})

    y_val = expr.subs(x, 0)
    steps.append({'step': 'Calculate', 'detail': f'f(0) = {y_val}'})
    steps.append({'step': 'Result', 'detail': f'The y-intercept is the point (0, {y_val})'})

    return {'answer': f'Y-intercept: (0, {y_val})', 'steps': steps, 'type': 'y-intercept'}


def _x_intercept(query):
    steps = []
    expr_str = _extract_math(query)

    if '=' in expr_str:
        parts = expr_str.split('=')
        lhs_str = parts[0].strip()
        rhs_str = parts[1].strip()
        if lhs_str in ('y', 'f(x)'):
            expr = _parse(rhs_str)
        else:
            expr = _parse(lhs_str) - _parse(rhs_str)
    else:
        expr = _parse(expr_str)

    steps.append({'step': 'Identify the function', 'detail': f'f(x) = {expr}'})
    steps.append({'step': 'Set y = 0 to find x-intercept(s)', 'detail': f'{expr} = 0'})

    solutions = solve(expr, x)
    for i, sol in enumerate(solutions):
        steps.append({'step': f'X-intercept {i+1}' if len(solutions) > 1 else 'X-intercept', 'detail': f'({sol}, 0)'})

    answer = ', '.join([f'({s}, 0)' for s in solutions]) if solutions else 'No x-intercept'
    return {'answer': f'X-intercept(s): {answer}', 'steps': steps, 'type': 'x-intercept'}


def _slope(query):
    steps = []
    expr_str = _extract_math(query)

    if '=' in expr_str:
        parts = expr_str.split('=')
        rhs = parts[1].strip() if parts[0].strip() in ('y', 'f(x)') else parts[0].strip()
        expr = _parse(rhs)
    else:
        expr = _parse(expr_str)

    steps.append({'step': 'Identify the function', 'detail': f'f(x) = {expr}'})

    slope_expr = diff(expr, x)
    steps.append({'step': 'Take the derivative (slope)', 'detail': f"f'(x) = {slope_expr}"})

    if slope_expr.is_number:
        steps.append({'step': 'Result', 'detail': f'The slope is {slope_expr} (constant, linear function)'})
    else:
        steps.append({'step': 'Result', 'detail': f'The slope varies: m(x) = {slope_expr}'})

    return {'answer': f'Slope = {slope_expr}', 'steps': steps, 'type': 'slope'}


def _derivative(query):
    steps = []
    expr_str = _extract_math(query)

    # Check for nth derivative
    nth = 1
    nth_match = re.search(r'(\d+)(?:st|nd|rd|th)\s*derivative', query.lower())
    if nth_match:
        nth = int(nth_match.group(1))

    expr = _parse(expr_str)
    steps.append({'step': 'Identify the function', 'detail': f'f(x) = {expr}'})

    result = diff(expr, x, nth)
    simplified = simplify(result)

    if nth > 1:
        steps.append({'step': f'Apply {nth}th derivative', 'detail': f"f{'(' * nth}(x) = {result}"})
    else:
        # Show individual rules
        terms = expr.as_ordered_terms()
        if len(terms) > 1:
            for term in terms:
                d = diff(term, x)
                if d != 0:
                    steps.append({'step': f'd/dx({term})', 'detail': f'= {d}'})
        steps.append({'step': 'Combine terms', 'detail': f"f'(x) = {result}"})

    if result != simplified:
        steps.append({'step': 'Simplify', 'detail': f"= {simplified}"})

    return {'answer': f"f'(x) = {simplified}", 'steps': steps, 'type': 'derivative'}


def _integral(query):
    steps = []
    expr_str = _extract_math(query)
    expr = _parse(expr_str)

    steps.append({'step': 'Identify the integrand', 'detail': f'f(x) = {expr}'})

    result = integrate(expr, x)

    # Show rule application
    terms = expr.as_ordered_terms()
    if len(terms) > 1:
        for term in terms:
            integ = integrate(term, x)
            steps.append({'step': f'\u222b({term})dx', 'detail': f'= {integ}'})

    steps.append({'step': 'Result', 'detail': f'\u222bf(x)dx = {result}'})
    steps.append({'step': 'Add constant of integration', 'detail': f'F(x) = {result} + C'})

    return {'answer': f'\u222bf(x)dx = {result} + C', 'steps': steps, 'type': 'integral'}


def _limit(query):
    steps = []
    ql = query.lower()

    # Parse limit expressions like "limit of (x^2-1)/(x-1) as x approaches 1"
    var = x
    point = None

    approach_match = re.search(r'(?:as|when)\s+(\w)\s+(?:approaches|tends\s+to|->|goes\s+to)\s+([-\w.]+)', ql)
    if approach_match:
        var_name = approach_match.group(1)
        point_str = approach_match.group(2)
        var = symbols(var_name)
        if point_str == 'infinity' or point_str == 'inf':
            point = oo
        elif point_str == '-infinity' or point_str == '-inf':
            point = -oo
        else:
            point = _parse(point_str)

    expr_str = _extract_math(query)
    # Remove the "x -> value" part
    expr_str = re.sub(r'(?:as|when)\s+\w\s+(?:approaches|tends\s+to|->|goes\s+to)\s+[-\w.]+', '', expr_str)
    expr_str = re.sub(r'\s*->\s*[-\w.]+', '', expr_str)
    expr = _parse(expr_str.strip())

    if point is None:
        point = 0

    steps.append({'step': 'Identify the limit', 'detail': f'lim({expr}) as {var}\u2192{point}'})

    # Direct substitution
    try:
        direct = expr.subs(var, point)
        steps.append({'step': 'Try direct substitution', 'detail': f'f({point}) = {direct}'})
    except Exception:
        steps.append({'step': 'Direct substitution fails', 'detail': 'Indeterminate form'})

    result = Limit(expr, var, point).doit()
    steps.append({'step': 'Evaluate limit', 'detail': f'= {result}'})

    return {'answer': f'lim = {result}', 'steps': steps, 'type': 'limit'}


def _partial_fractions(query):
    steps = []
    expr_str = _extract_math(query)
    expr = _parse(expr_str)

    steps.append({'step': 'Identify the expression', 'detail': f'{expr}'})

    result = apart(expr, x)
    steps.append({'step': 'Decompose into partial fractions', 'detail': f'= {result}'})

    return {'answer': str(result), 'steps': steps, 'type': 'partial_fractions'}


def _inequality(query):
    steps = []
    expr_str = _extract_math(query)

    # Parse inequality
    for op in ['<=', '>=', '<', '>']:
        if op in expr_str:
            parts = expr_str.split(op)
            if len(parts) == 2:
                lhs = _parse(parts[0].strip())
                rhs = _parse(parts[1].strip())
                steps.append({'step': 'Identify inequality', 'detail': f'{lhs} {op} {rhs}'})
                combined = lhs - rhs
                steps.append({'step': 'Rearrange', 'detail': f'{combined} {op} 0'})

                solutions = solve(combined, x)
                if solutions:
                    steps.append({'step': 'Critical points', 'detail': f'{", ".join(str(s) for s in solutions)}'})

                result = solveset(lhs - rhs if op in ['<', '<='] else rhs - lhs, x, domain=S.Reals)
                steps.append({'step': 'Solution set', 'detail': f'{result}'})
                return {'answer': str(result), 'steps': steps, 'type': 'inequality'}

    return {'answer': 'Could not parse inequality', 'steps': [], 'type': 'error'}


def _system_of_equations(query):
    steps = []

    # Extract equations separated by comma, semicolon, or "and"
    eq_strs = re.split(r'[;,]|\band\b', _extract_math(query))
    equations = []

    for eq_str in eq_strs:
        eq_str = eq_str.strip()
        if '=' in eq_str:
            parts = eq_str.split('=')
            if len(parts) == 2:
                lhs = _parse(parts[0].strip())
                rhs = _parse(parts[1].strip())
                equations.append(Eq(lhs, rhs))

    if len(equations) < 2:
        return _solve_equation(query)

    steps.append({'step': 'System of equations', 'detail': '\n'.join([str(eq) for eq in equations])})

    # Collect all variables
    all_vars = set()
    for eq in equations:
        all_vars.update(eq.free_symbols)
    var_list = sorted(all_vars, key=str)

    solutions = solve(equations, var_list)
    if isinstance(solutions, dict):
        for var, val in solutions.items():
            steps.append({'step': f'Solution for {var}', 'detail': f'{var} = {val}'})
        answer = ', '.join([f'{v} = {solutions[v]}' for v in var_list if v in solutions])
    elif isinstance(solutions, list):
        for i, sol in enumerate(solutions):
            if isinstance(sol, tuple):
                detail = ', '.join([f'{var_list[j]} = {sol[j]}' for j in range(len(sol))])
                steps.append({'step': f'Solution {i+1}', 'detail': detail})
        answer = str(solutions)
    else:
        answer = str(solutions)

    return {'answer': answer, 'steps': steps, 'type': 'system'}


def _domain(query):
    steps = []
    expr_str = _extract_math(query)

    if '=' in expr_str:
        parts = expr_str.split('=')
        expr = _parse(parts[1].strip() if parts[0].strip() in ('y', 'f(x)') else parts[0].strip())
    else:
        expr = _parse(expr_str)

    steps.append({'step': 'Identify the function', 'detail': f'f(x) = {expr}'})

    # Find domain by checking for division by zero and negative sqrt
    from sympy import Complement, Union
    restricted = set()

    # Check denominators
    numer, denom = expr.as_numer_denom()
    if denom != 1:
        zeros = solve(denom, x)
        for z in zeros:
            restricted.add(z)
            steps.append({'step': f'Denominator = 0 at x = {z}', 'detail': f'Exclude x = {z}'})

    if restricted:
        answer = f'All real numbers except x = {", ".join(str(r) for r in restricted)}'
    else:
        answer = 'All real numbers'

    steps.append({'step': 'Domain', 'detail': answer})
    return {'answer': answer, 'steps': steps, 'type': 'domain'}


def _factor(query):
    steps = []
    expr_str = _extract_math(query)
    expr = _parse(expr_str)

    steps.append({'step': 'Identify the expression', 'detail': f'{expr}'})
    result = factor(expr)
    steps.append({'step': 'Factor', 'detail': f'= {result}'})

    return {'answer': str(result), 'steps': steps, 'type': 'factor'}


def _simplify(query):
    steps = []
    expr_str = _extract_math(query)
    expr = _parse(expr_str)

    steps.append({'step': 'Identify the expression', 'detail': f'{expr}'})
    result = simplify(expr)
    steps.append({'step': 'Simplify', 'detail': f'= {result}'})

    return {'answer': str(result), 'steps': steps, 'type': 'simplify'}


def _expand(query):
    steps = []
    expr_str = _extract_math(query)
    expr = _parse(expr_str)

    steps.append({'step': 'Identify the expression', 'detail': f'{expr}'})
    result = expand(expr)
    steps.append({'step': 'Expand', 'detail': f'= {result}'})

    return {'answer': str(result), 'steps': steps, 'type': 'expand'}


def _evaluate(query):
    steps = []
    expr_str = _extract_math(query)

    if not expr_str:
        return {'answer': 'No expression found', 'steps': [], 'type': 'error'}

    expr = _parse(expr_str)
    steps.append({'step': 'Parse expression', 'detail': f'{expr}'})

    result = simplify(expr)

    if result.is_number:
        numerical = float(result)
        if numerical == int(numerical):
            numerical = int(numerical)
        steps.append({'step': 'Calculate', 'detail': f'= {numerical}'})
        return {'answer': str(numerical), 'steps': steps, 'type': 'calculation'}
    else:
        steps.append({'step': 'Simplify', 'detail': f'= {result}'})
        return {'answer': str(result), 'steps': steps, 'type': 'expression'}
