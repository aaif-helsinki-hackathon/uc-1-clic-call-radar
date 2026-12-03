"""CLIC Innovation's three themes, as reference data for the judge and the app.

Condensed from research/clic-reference.md (clicinnovation.fi theme pages and SRIAs).
Edit the texts here to change what the judge looks for; then rescore (score.py --all).
"""

THEMES = {
    "energy_systems": {
        "label": "Energy systems",
        "default_weight": 50,
        "definition": (
            "Flexible and resilient future energy systems, developed and demonstrated at scale. "
            "Core: sector integration and sector coupling (electricity, gas, fuels, heat), energy "
            "conversion and storage, Power-to-X, e-fuels, the hydrogen value chain and hydrogen "
            "valleys, carbon capture and utilisation (CCU/CCUS, bio-CO2), electrification of "
            "industry, heating and transport, demand-side flexibility, smart grids, grid capacity "
            "and HVDC, district heating and excess heat, security of supply and energy "
            "independence, energy markets, regulation and market models, digitalisation of "
            "energy systems (digital twins, AI optimisation, cybersecurity), industrial parks "
            "as energy hubs, energy communities. "
            "Not core: nuclear fission or fusion, wind or solar hardware R&D, battery cell "
            "chemistry, vehicle or vessel engineering."
        ),
    },
    "circular_economy": {
        "label": "Circular economy",
        "default_weight": 30,
        "definition": (
            "Systemic change from the linear take-make-dispose model to circulating materials, "
            "products and value. Core: valorisation of side streams and waste streams, "
            "redesigning value chains and ecosystems, extending product lifetime (reuse, repair, "
            "refurbishment, remanufacturing), recycling (mechanical, chemical, advanced) of "
            "plastics, packaging, textiles, technical plastics and composites, design for "
            "recycling, digital product passports and traceability, critical and strategic raw "
            "materials, rare earths, urban mining, battery and WEEE value chains, industrial "
            "symbiosis, industrial water circularity and nutrient recovery, carbon cycling "
            "(CO2 as feedstock), circular cities and regions, circular business models, public "
            "procurement and market shaping, EU rules such as PPWR and ESPR."
        ),
    },
    "bioeconomy": {
        "label": "Bioeconomy",
        "default_weight": 20,
        "definition": (
            "Forest-based circular bioeconomy: high-value materials and chemicals from wood "
            "fibres and other renewable biomass. Core: cellulose, nanocellulose, lignin, "
            "hemicellulose and bark-based products, high-performance fibres, fibre-based and "
            "bio-based packaging and barrier materials, biocomposites (wood-polymer and natural "
            "fibre composites), bio-based chemicals, biopolymers, bioplastics, coatings and "
            "adhesives, biorefineries and fractionation, industrial biotechnology, bio-based "
            "side streams (agro-food, macroalgae), regional bioeconomy value chains and hubs, "
            "sustainable biomass supply. "
            "Not core: farming and food production science, fisheries, forestry management, "
            "biodiversity conservation or health biotechnology without a bio-based materials or "
            "chemicals angle."
        ),
    },
}

CLIC_CONTEXT = (
    "CLIC Innovation is a Finnish not-for-profit open innovation cluster owned by industry and "
    "research organisations. It prepares and coordinates collaborative research, development "
    "and innovation (RDI) projects in three themes: energy systems, circular economy and "
    "bioeconomy. It builds large multi-partner consortia of companies, universities, research "
    "institutes, cities and regions, typically for innovation actions, pilots, demonstrations, "
    "hubs and ecosystem or coordination actions. It is not a laboratory."
)
