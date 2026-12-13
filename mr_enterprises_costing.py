"""
M.R. Enterprises - V3 / V4 Electrical Stamping Cost Calculator

Run:
    python mr_enterprises_costing.py

The calculator estimates cost and selling price for:
    1. V3 loose stamping
    2. V3 aluminium die-cast stamping
    3. V4 loose stamping
    4. V4 aluminium die-cast stamping

Important:
- Steel scrap percentage is the share of incoming sheet weight that becomes scrap.
- Steel cost is calculated per kg of finished product using the actual usable steel yield.
- Aluminium content is entered as kg of aluminium in 1 kg of finished die-cast product.
- All cost inputs are in INR (₹), excluding GST.
- Enter actual figures for each product. Defaults are based only on previously shared
  figures and must be verified before using prices for customer quotations.
"""

from dataclasses import dataclass
from typing import Optional


def ask_float(label: str, default: Optional[float] = None,
              minimum: Optional[float] = None,
              maximum: Optional[float] = None) -> float:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"{label}{suffix}: ").strip()
        if raw == "" and default is not None:
            value = float(default)
        else:
            try:
                value = float(raw)
            except ValueError:
                print("Please enter a number.")
                continue

        if minimum is not None and value < minimum:
            print(f"Value must be at least {minimum}.")
            continue
        if maximum is not None and value > maximum:
            print(f"Value must be no more than {maximum}.")
            continue
        return value


def ask_choice(label: str, choices: tuple[str, ...], default: str) -> str:
    choices_text = "/".join(choices)
    while True:
        raw = input(f"{label} ({choices_text}) [{default}]: ").strip().lower()
        value = raw or default
        if value in choices:
            return value
        print(f"Choose one of: {choices_text}")


@dataclass
class ProductInputs:
    name: str
    steel_sheet_rate: float
    steel_scrap_percent: float
    steel_scrap_rate: float
    steel_kg_per_finished_kg: float
    conversion_cost: float
    conversion_basis: str  # "input" or "finished"
    aluminium_rate: float
    aluminium_kg_per_finished_kg: float
    aluminium_scrap_percent: float
    aluminium_scrap_rate: float
    die_casting_conversion_per_finished_kg: float
    labour_overheads_per_finished_kg: float
    margin_percent: float
    bundle_weight_kg: float


@dataclass
class CostResult:
    name: str
    steel_cost: float
    steel_conversion: float
    aluminium_cost: float
    die_casting_conversion: float
    labour_overheads: float
    total_cost_per_kg: float
    selling_price_per_kg: float
    profit_per_kg: float
    bundle_weight_kg: float
    cost_per_bundle: float
    selling_price_per_bundle: float
    profit_per_bundle: float


def calculate_cost(p: ProductInputs) -> CostResult:
    steel_scrap = p.steel_scrap_percent / 100.0
    aluminium_scrap = p.aluminium_scrap_percent / 100.0

    if not 0 <= steel_scrap < 1:
        raise ValueError("Steel scrap percentage must be from 0% to below 100%.")
    if not 0 <= aluminium_scrap < 1:
        raise ValueError("Aluminium scrap percentage must be from 0% to below 100%.")
    if p.steel_kg_per_finished_kg < 0 or p.aluminium_kg_per_finished_kg < 0:
        raise ValueError("Material consumption cannot be negative.")
    if p.steel_kg_per_finished_kg == 0 and p.aluminium_kg_per_finished_kg == 0:
        raise ValueError("At least one material consumption value must be positive.")
    if p.margin_percent < 0 or p.margin_percent >= 100:
        raise ValueError("Profit margin must be at least 0% and below 100%.")
    if p.conversion_basis not in ("input", "finished"):
        raise ValueError("Conversion basis must be 'input' or 'finished'.")

    # Steel input required to obtain the stated kg of usable steel in 1 kg
    # of finished product. Scrap is a percentage of incoming sheet weight.
    steel_input_kg = (
        p.steel_kg_per_finished_kg / (1.0 - steel_scrap)
        if p.steel_kg_per_finished_kg > 0 else 0.0
    )
    steel_scrap_kg = steel_input_kg * steel_scrap
    steel_cost = (
        steel_input_kg * p.steel_sheet_rate
        - steel_scrap_kg * p.steel_scrap_rate
    )

    if p.conversion_basis == "input":
        steel_conversion = steel_input_kg * p.conversion_cost
    else:
        steel_conversion = p.steel_kg_per_finished_kg * p.conversion_cost

    # Aluminium scrap/recovery is calculated on aluminium input weight.
    aluminium_input_kg = (
        p.aluminium_kg_per_finished_kg / (1.0 - aluminium_scrap)
        if p.aluminium_kg_per_finished_kg > 0 else 0.0
    )
    aluminium_scrap_kg = aluminium_input_kg * aluminium_scrap
    aluminium_cost = (
        aluminium_input_kg * p.aluminium_rate
        - aluminium_scrap_kg * p.aluminium_scrap_rate
    )

    total_cost = (
        steel_cost
        + steel_conversion
        + aluminium_cost
        + p.die_casting_conversion_per_finished_kg
        + p.labour_overheads_per_finished_kg
    )

    # Margin means profit as a percentage of selling price, not markup on cost.
    selling_price = total_cost / (1.0 - p.margin_percent / 100.0)
    profit = selling_price - total_cost

    bundle_cost = total_cost * p.bundle_weight_kg
    bundle_selling = selling_price * p.bundle_weight_kg
    bundle_profit = profit * p.bundle_weight_kg

    return CostResult(
        name=p.name,
        steel_cost=steel_cost,
        steel_conversion=steel_conversion,
        aluminium_cost=aluminium_cost,
        die_casting_conversion=p.die_casting_conversion_per_finished_kg,
        labour_overheads=p.labour_overheads_per_finished_kg,
        total_cost_per_kg=total_cost,
        selling_price_per_kg=selling_price,
        profit_per_kg=profit,
        bundle_weight_kg=p.bundle_weight_kg,
        cost_per_bundle=bundle_cost,
        selling_price_per_bundle=bundle_selling,
        profit_per_bundle=bundle_profit,
    )


def get_product_inputs(name: str, defaults: dict) -> ProductInputs:
    print("\n" + "=" * 68)
    print(f"ENTER COSTING DETAILS: {name}")
    print("Use cost per kg of finished product unless the prompt says otherwise.")
    print("=" * 68)

    steel_sheet_rate = ask_float(
        "CRC sheet purchase rate (₹/kg)", defaults["steel_sheet_rate"], 0
    )
    steel_scrap_percent = ask_float(
        "Steel scrap generated (% of incoming sheet weight)",
        defaults["steel_scrap_percent"], 0, 99.99
    )
    steel_scrap_rate = ask_float(
        "Steel scrap recovery/selling rate (₹/kg)",
        defaults["steel_scrap_rate"], 0
    )
    steel_kg = ask_float(
        "Usable steel in 1 kg finished product (kg)",
        defaults["steel_kg"], 0
    )

    conversion_cost = ask_float(
        "Stamping/manufacturing conversion cost (₹ per kg)",
        defaults["conversion_cost"], 0
    )
    conversion_basis = ask_choice(
        "Is this conversion cost charged per kg of sheet INPUT or finished steel OUTPUT?",
        ("input", "finished"), defaults["conversion_basis"]
    )

    aluminium_rate = ask_float(
        "Aluminium purchase rate (₹/kg; enter 0 for loose stamping)",
        defaults["aluminium_rate"], 0
    )
    aluminium_kg = ask_float(
        "Usable aluminium in 1 kg finished product (kg; 0 for loose)",
        defaults["aluminium_kg"], 0
    )
    aluminium_scrap_percent = ask_float(
        "Aluminium scrap/runner percentage (% of aluminium input)",
        defaults["aluminium_scrap_percent"], 0, 99.99
    )
    aluminium_scrap_rate = ask_float(
        "Aluminium scrap recovery rate (₹/kg)",
        defaults["aluminium_scrap_rate"], 0
    )
    die_casting_conversion = ask_float(
        "Die-casting conversion cost (₹ per kg finished product; 0 if none)",
        defaults["die_casting_conversion"], 0
    )
    labour_overheads = ask_float(
        "Additional labour + power + packing + overheads (₹/kg finished)",
        defaults["labour_overheads"], 0
    )
    margin = ask_float(
        "Desired PROFIT MARGIN (% of selling price)",
        defaults["margin"], 0, 99.99
    )
    bundle_weight = ask_float(
        "Bundle weight (kg; enter 0 if not required)",
        defaults["bundle_weight"], 0
    )

    return ProductInputs(
        name=name,
        steel_sheet_rate=steel_sheet_rate,
        steel_scrap_percent=steel_scrap_percent,
        steel_scrap_rate=steel_scrap_rate,
        steel_kg_per_finished_kg=steel_kg,
        conversion_cost=conversion_cost,
        conversion_basis=conversion_basis,
        aluminium_rate=aluminium_rate,
        aluminium_kg_per_finished_kg=aluminium_kg,
        aluminium_scrap_percent=aluminium_scrap_percent,
        aluminium_scrap_rate=aluminium_scrap_rate,
        die_casting_conversion_per_finished_kg=die_casting_conversion,
        labour_overheads_per_finished_kg=labour_overheads,
        margin_percent=margin,
        bundle_weight_kg=bundle_weight,
    )


def print_result(r: CostResult) -> None:
    print("\n" + "-" * 68)
    print(r.name.upper())
    print("-" * 68)
    rows = [
        ("Net steel material cost", r.steel_cost),
        ("Stamping/manufacturing conversion", r.steel_conversion),
        ("Net aluminium material cost", r.aluminium_cost),
        ("Die-casting conversion", r.die_casting_conversion),
        ("Additional labour and overheads", r.labour_overheads),
        ("TOTAL COST PER KG", r.total_cost_per_kg),
        ("SELLING PRICE PER KG", r.selling_price_per_kg),
        ("PROFIT PER KG", r.profit_per_kg),
    ]
    for label, value in rows:
        print(f"{label:<43} ₹{value:>12,.2f}")

    if r.bundle_weight_kg > 0:
        print(f"\nBundle weight: {r.bundle_weight_kg:.3f} kg")
        print(f"{'Cost per bundle':<43} ₹{r.cost_per_bundle:>12,.2f}")
        print(f"{'Selling price per bundle':<43} ₹{r.selling_price_per_bundle:>12,.2f}")
        print(f"{'Profit per bundle':<43} ₹{r.profit_per_bundle:>12,.2f}")


def main() -> None:
    print("\nM.R. ENTERPRISES - V3 / V4 STAMPING COST CALCULATOR")
    print("Currency: INR | GST excluded")
    print("\nDefault values from previously shared figures:")
    print("CRC ₹63.25/kg | steel scrap 55% | scrap recovery ₹37/kg")
    print("Conversion ₹9.50/kg (confirm whether input kg or finished kg)")
    print("Bundle reference: 2.66 kg (change if product bundle differs)")
    print("\nFor die-cast products, enter actual aluminium rate, aluminium")
    print("content, runner/reject recovery and die-casting conversion cost.")

    common_defaults = {
        "steel_sheet_rate": 63.25,
        "steel_scrap_percent": 55.0,
        "steel_scrap_rate": 37.0,
        "conversion_cost": 9.50,
        "conversion_basis": "input",
        "aluminium_rate": 0.0,
        "aluminium_scrap_percent": 0.0,
        "aluminium_scrap_rate": 0.0,
        "die_casting_conversion": 0.0,
        "labour_overheads": 0.0,
        "margin": 15.0,
        "bundle_weight": 2.66,
    }

    products = [
        ("V3 Loose", {**common_defaults, "steel_kg": 1.0, "aluminium_kg": 0.0}),
        ("V3 Aluminium Die Cast", {**common_defaults, "steel_kg": 0.0, "aluminium_kg": 0.0}),
        ("V4 Loose", {**common_defaults, "steel_kg": 1.0, "aluminium_kg": 0.0}),
        ("V4 Aluminium Die Cast", {**common_defaults, "steel_kg": 0.0, "aluminium_kg": 0.0}),
    ]

    results = []
    for name, defaults in products:
        print("\nNOTE: For die-cast products, enter the actual steel kg AND aluminium kg")
        print("contained in 1 kg of finished product. Their sum will usually be near 1.")
        p = get_product_inputs(name, defaults)
        try:
            results.append(calculate_cost(p))
        except ValueError as exc:
            print(f"Could not calculate {name}: {exc}")

    if results:
        print("\n\n" + "=" * 84)
        print("SUMMARY - ALL PRODUCTS")
        print("=" * 84)
        print(f"{'Product':<28}{'Cost/kg':>14}{'Sell/kg':>14}{'Profit/kg':>14}{'Sell/bundle':>14}")
        for r in results:
            bundle_price = (
                f"₹{r.selling_price_per_bundle:,.2f}"
                if r.bundle_weight_kg > 0 else "-"
            )
            print(
                f"{r.name:<28}"
                f"₹{r.total_cost_per_kg:>12,.2f}"
                f"₹{r.selling_price_per_kg:>12,.2f}"
                f"₹{r.profit_per_kg:>12,.2f}"
                f"{bundle_price:>14}"
            )
        print("\nAll figures are estimates from the inputs entered. Verify material")
        print("weights, scrap percentages, recovery rates and conversion-cost basis")
        print("before using the results as customer quotations.")


if __name__ == "__main__":
    main()
