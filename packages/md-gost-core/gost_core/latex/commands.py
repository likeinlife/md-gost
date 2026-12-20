"""TeX commands with structural meaning to the parser and editor."""


def _commands(names: str) -> frozenset[str]:
    return frozenset(rf"\{name}" for name in names.split())


INTEGRALS = _commands("int iint iiint iiiint oint oiint oiiint")
OPERATORS = INTEGRALS | _commands(
    "sum prod coprod bigcup bigcap bigvee bigwedge bigoplus bigotimes bigodot "
    "biguplus bigsqcup bigsqcap",
)
LIMITS = _commands("lim limsup liminf min max inf sup argmin argmax det gcd Pr")
FUNCTIONS = LIMITS | _commands(
    "sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh coth log ln lg exp arg "
    "deg dim hom ker mod bmod tg ctg arctg arcctg sh ch th cth sgn rank tr",
)
ACCENTS = _commands(
    "vec hat widehat tilde widetilde bar dot ddot dddot ddddot breve check acute grave mathring",
)
FONTS = _commands(
    "mathrm mathit mathbf boldsymbol bm mathbb mathcal mathscr mathfrak mathsf mathtt mathnormal",
)
TEXT = _commands(
    "text mbox hbox textrm textnormal textbf textit textsf texttt operatorname operatorname*",
)
BINOMIALS = _commands("binom dbinom tbinom")
FRACTIONS = _commands("frac dfrac tfrac cfrac")
ARROWS = _commands("xleftarrow xrightarrow xleftrightarrow")
UNARY = (
    ACCENTS
    | FONTS
    | ARROWS
    | _commands(
        "sqrt overline underline overbrace underbrace overrightarrow overleftarrow "
        "overleftrightarrow underrightarrow underleftarrow boxed phantom hphantom "
        "vphantom pmod not mathop mathord mathrel mathbin",
    )
)
BINARY = FRACTIONS | BINOMIALS | _commands("overset underset stackrel")
STYLES = _commands("displaystyle textstyle scriptstyle scriptscriptstyle")
SIZED = _commands(
    "big Big bigg Bigg bigl Bigl biggl Biggl bigr Bigr biggr Biggr bigm Bigm biggm Biggm",
)
DELIMITERS = frozenset("()[]|./<>⟨⟩‖⌊⌋⌈⌉") | _commands(
    "{ } | lbrace rbrace langle rangle lvert rvert vert lVert rVert Vert lfloor rfloor "
    "lceil rceil lbrack rbrack lparen rparen backslash uparrow downarrow updownarrow "
    "Uparrow Downarrow Updownarrow lgroup rgroup",
)
