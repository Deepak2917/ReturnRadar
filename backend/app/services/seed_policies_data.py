"""Policy clauses (100+) and multilingual issue exemplars for ReturnRadar."""

from __future__ import annotations

# Each tuple/dict builds rich PolicyClause entries across all channels:
# general_return, refund, replacement, warranty, exception, condition, alternative_support, documentation
def build_policy_clauses_seed() -> list[dict]:
    clauses: list[dict] = []

    def add(
        code: str,
        doc: str,
        title: str,
        ctype: str,
        cat: str,
        seller: str,
        remedy: str,
        content: str,
        page: int = 1,
        scope: str | None = None,
        dur_val: int | None = None,
        dur_unit: str | None = None,
        basis: str | None = None,
        mandatory_exc: bool = False,
        parent: str | None = None,
        related: str | None = None,
        conditions: list[tuple[str, str, str, str]] | None = None,
    ) -> None:
        lang = "hi" if doc.startswith("HI_") else "te" if doc.startswith("TE_") else "en"
        clauses.append(
            {
                "clause_code": code,
                "doc_key": doc,
                "section_title": title,
                "clause_type": ctype,
                "category": cat,
                "seller_name": seller,
                "remedy_type": remedy,
                "language": lang,
                "content": content,
                "source_page": page,
                "product_scope": scope,
                "duration_value": dur_val,
                "duration_unit": dur_unit,
                "counting_basis": basis,
                "is_mandatory_exception": mandatory_exc,
                "parent_clause_code": parent,
                "related_clause_codes": related,
                "conditions": conditions or [],
            }
        )

    # =========================================================
    # 1. BazaarCart Electronics (Core Demo + Conflict Clauses)
    # =========================================================
    add(
        "BC-EL-GEN-01", "BC_ELEC_V21", "General Electronics Return Window",
        "general_return", "Electronics", "BazaarCart", "return_refund",
        "Customers may return eligible sealed electronics products within 14 calendar days of delivery when unused and unopened.",
        page=1, dur_val=14, dur_unit="days", basis="delivery",
        related="BC-EL-EXC-01,BC-EL-EXC-02,BC-EL-COND-01",
    )
    add(
        "BC-EL-REP-01", "BC_ELEC_V21", "Electronics Functional Defect Replacement Window",
        "replacement", "Electronics", "BazaarCart", "replacement",
        "Electronics products including wireless earbuds and audio accessories with functional or manufacturing defects qualify for replacement within 7 calendar days of delivery.",
        page=2, scope="earbud,earphone,audio,wireless earbuds,echobuds", dur_val=7, dur_unit="days", basis="delivery",
        related="BC-EL-EXC-01,BC-EL-EXC-02,BC-EL-COND-02,BC-EL-DOC-01,BC-EL-WAR-01",
    )
    add(
        "BC-EL-REP-LIST-01", "BC_ELEC_LISTING", "Product Listing Replacement Disclosure (Audio)",
        "replacement", "Electronics", "BazaarCart", "replacement",
        "Product listing & invoice summary states: 10-day replacement from delivery for manufacturing defects on KaveriTech EchoBuds wireless earbuds.",
        page=1, scope="earbud,earphone,audio,wireless earbuds,echobuds", dur_val=10, dur_unit="days", basis="delivery",
        related="BC-EL-EXC-01,BC-EL-EXC-02",
    )
    add(
        "BC-EL-EXC-01", "BC_ELEC_V21", "Opened In-Ear Audio Preference Exclusion",
        "exception", "Electronics", "BazaarCart", "return_refund",
        "Mandatory Exclusion: Opened in-ear audio products (earbuds, earphones, neckbands) cannot be returned or refunded solely due to customer preference, sound taste, or change of mind for hygiene reasons.",
        page=3, scope="earbud,earphone,neckband,in-ear audio,echobuds", mandatory_exc=True, parent="BC-EL-GEN-01",
        conditions=[("is_opened", "Product packaging is opened", "true", "excludes")],
    )
    add(
        "BC-EL-EXC-02", "BC_ELEC_V21", "Accidental & Physical Damage Exclusion",
        "exception", "Electronics", "BazaarCart", "replacement",
        "Mandatory Exclusion: Physical breakage, cracked screens, bent pins, or liquid/water spill damage caused after delivery are excluded from seller replacement and standard return.",
        page=3, scope="all", mandatory_exc=True, parent="BC-EL-REP-01",
        conditions=[
            ("accidental_damage", "Accidental or liquid damage occurred", "true", "excludes"),
            ("physical_damage", "Physical damage occurred after delivery", "true", "excludes"),
        ],
    )
    add(
        "BC-EL-EXC-03", "BC_ELEC_V21", "Tampered Serial Number or Missing Box Exclusion",
        "exception", "Electronics", "BazaarCart", "replacement",
        "Devices with removed serial labels, missing original charging case, or altered IMEI stickers are excluded from doorstep replacement.",
        page=4, mandatory_exc=True, parent="BC-EL-REP-01",
        conditions=[("has_invoice_and_box", "Original invoice and box/accessories available", "false", "excludes")],
    )
    add(
        "BC-EL-COND-01", "BC_ELEC_V21", "Sealed Retail Packaging Condition",
        "condition", "Electronics", "BazaarCart", "return_refund",
        "Non-defective electronics returns require unopened manufacturer tamper-evident seal, original MRP box, and all bundled accessories.",
        page=2, parent="BC-EL-GEN-01",
        conditions=[("is_opened", "Product packaging is opened", "false", "required")],
    )
    add(
        "BC-EL-COND-02", "BC_ELEC_V21", "Defect Troubleshooting Verification",
        "condition", "Electronics", "BazaarCart", "replacement",
        "For functional defects such as one-side audio failure or charging issues, customers must confirm no physical or liquid damage and keep original accessories ready for pickup inspection.",
        page=2, parent="BC-EL-REP-01",
        conditions=[("has_invoice_and_box", "Original invoice and retail box available", "true", "required")],
    )
    add(
        "BC-EL-DOC-01", "BC_ELEC_V21", "Electronics Claim Documentation",
        "documentation", "Electronics", "BazaarCart", "replacement",
        "Required documentation: tax invoice copy, original retail box with serial number, charging cable, and ear tips.",
        page=4,
    )
    add(
        "BC-EL-WAR-01", "BC_ELEC_V21", "Manufacturer Warranty Referral After Replacement Window",
        "warranty", "Electronics", "BazaarCart", "warranty",
        "Manufacturing defects discovered after the 7-day seller replacement period are covered under the 12-month manufacturer warranty directly with authorized service centers.",
        page=5, dur_val=12, dur_unit="months", basis="delivery_or_purchase",
    )
    add(
        "BC-EL-ALT-01", "BC_ELEC_V21", "Out-of-Window Brand Service Center Route",
        "alternative_support", "Electronics", "BazaarCart", "alternative_support",
        "When seller return or replacement expires, customers retain full statutory warranty rights with the manufacturer service center using the BazaarCart digital invoice.",
        page=5,
    )
    add(
        "BC-EL-WRONG-01", "BC_ELEC_V21", "Wrong Item or Variant Delivery Replacement",
        "replacement", "Electronics", "BazaarCart", "replacement",
        "If an incorrect model, colour, or wrong item is delivered, report within 7 calendar days of delivery for free reverse pickup and replacement or refund.",
        page=2, dur_val=7, dur_unit="days", basis="delivery",
        related="BC-EL-EXC-02,BC-EL-DOC-01",
    )
    add(
        "BC-EL-MISS-01", "BC_ELEC_V21", "Missing Accessories in Box Policy",
        "replacement", "Electronics", "BazaarCart", "replacement",
        "Missing cables, ear tips, adapters, or manuals must be reported within 7 days of delivery with unboxing/box serial confirmation for accessory dispatch or unit replacement.",
        page=3, dur_val=7, dur_unit="days", basis="delivery",
    )
    add(
        "BC-EL-REF-01", "BC_ELEC_V21", "Electronics Refund Timeline & Mode",
        "refund", "Electronics", "BazaarCart", "return_refund",
        "Approved electronics refunds are credited to the original UPI/card payment method within 5 business days after pickup quality check passes.",
        page=4,
    )
    add(
        "BC-EL-TAB-01", "BC_ELEC_V21", "Smartphones & Tablets Non-Returnable For Preference",
        "exception", "Electronics", "BazaarCart", "return_refund",
        "Smartphones and tablets (such as NovaPhone and PrismPad) are replacement-only for defects within 7 days and are excluded from preference returns once activated or unsealed.",
        page=3, scope="tablet,smartphone,novaphone,prismpad", mandatory_exc=True,
        conditions=[("is_opened", "Device unsealed or activated", "true", "excludes")],
    )
    add(
        "BC-EL-TAB-02", "BC_ELEC_V21", "Tablet Accidental Screen Damage Exclusion",
        "exception", "Electronics", "BazaarCart", "warranty",
        "Broken glass, drop impact, or liquid ingress on tablets and smartphones is excluded from seller replacement and standard manufacturer warranty; paid authorized repair applies.",
        page=5, scope="tablet,smartphone,prismpad,novaphone", mandatory_exc=True,
        conditions=[("accidental_damage", "Accidental drop or liquid damage", "true", "excludes")],
    )

    # =========================================================
    # 2. BazaarCart General, Accessories, Footwear, Home, Furniture
    # =========================================================
    add("BC-GEN-REF-01", "BC_GEN_V20", "Standard Marketplace Refund Processing", "refund", "All", "BazaarCart", "return_refund", "Refunds for approved returns are initiated upon courier pickup verification and settle within 3 to 7 working days.", page=1)
    add("BC-GEN-PICK-01", "BC_GEN_V20", "Doorstep Pickup Availability", "condition", "All", "BazaarCart", "return_refund", "Free doorstep reverse pickup is available across serviceable PIN codes; product must be packed securely.", page=2)
    add("BC-GEN-DOC-01", "BC_GEN_V20", "Invoice & Order ID Requirement", "documentation", "All", "BazaarCart", "return_refund", "Customers must retain order ID and tax invoice for all return, replacement, and warranty claims.", page=2)
    add("BC-GEN-EXC-01", "BC_GEN_V20", "Misuse & Unauthorized Repair Exclusion", "exception", "All", "BazaarCart", "warranty", "Products opened or repaired by unauthorized third-party technicians void seller replacement and manufacturer warranty.", page=3, mandatory_exc=True)
    add("BC-ACC-GEN-01", "BC_GEN_V20", "Accessories 7-Day Return & Replacement", "general_return", "Accessories", "BazaarCart", "return_refund", "Phone cases, cables, and chargers may be returned or replaced within 7 calendar days of delivery if unused or defective.", page=4, dur_val=7, dur_unit="days", basis="delivery", related="BC-ACC-EXC-01")
    add("BC-ACC-GEN-02", "BC_GEN_V20", "Phone Cover 10-Day Return Window", "general_return", "Accessories", "BazaarCart", "return_refund", "Mobile back covers and protective cases qualify for 10-day return from delivery if unused and free of scratches.", page=4, scope="cover,case,shieldcase", dur_val=10, dur_unit="days", basis="delivery")
    add("BC-ACC-EXC-01", "BC_GEN_V20", "Burn & Surge Damage on Chargers Exclusion", "exception", "Accessories", "BazaarCart", "replacement", "Physical burn marks, cut cables, or high-voltage surge damage on chargers are excluded from replacement.", page=4, mandatory_exc=True, parent="BC-ACC-GEN-01", conditions=[("physical_damage", "Physical burn or cut damage", "true", "excludes")])
    add("BC-FW-GEN-01", "BC_GEN_V20", "Footwear 10-Day Return & Size Exchange", "general_return", "Footwear", "BazaarCart", "return_refund", "Footwear sold on BazaarCart carries a 10-day return and size exchange window from delivery.", page=5, dur_val=10, dur_unit="days", basis="delivery", related="BC-FW-EXC-01")
    add("BC-FW-EXC-01", "BC_GEN_V20", "Outdoor Worn Footwear Exclusion", "exception", "Footwear", "BazaarCart", "return_refund", "Shoes with outdoor sole wear, dirt marks, or missing shoebox/tags cannot be returned or exchanged.", page=5, mandatory_exc=True, parent="BC-FW-GEN-01", conditions=[("is_unused", "Footwear is unused indoors only", "false", "excludes")])
    add("BC-CL-GEN-01", "BC_GEN_V20", "Clothing 10-Day Return Policy", "general_return", "Clothing", "BazaarCart", "return_refund", "Apparel items may be returned within 10 days of delivery with price tags intact and unwashed.", page=5, dur_val=10, dur_unit="days", basis="delivery", related="BC-CL-EXC-01")
    add("BC-CL-EXC-01", "BC_GEN_V20", "Washed or Tagless Apparel Exclusion", "exception", "Clothing", "BazaarCart", "return_refund", "Washed, altered, perfumed, or tag-removed garments are excluded from return.", page=5, mandatory_exc=True, parent="BC-CL-GEN-01", conditions=[("is_unused", "Garment unwashed with tags intact", "false", "excludes")])
    add("BC-HA-GEN-01", "BC_GEN_V20", "Small Home Appliances 7-Day Return", "general_return", "Home appliances", "BazaarCart", "return_refund", "Air purifiers and small appliances carry a 7-day return or replacement window from delivery.", page=6, dur_val=7, dur_unit="days", basis="delivery", related="BC-HA-WAR-01")
    add("BC-HA-WAR-01", "BC_GEN_V20", "Home Appliances 12-Month Brand Warranty", "warranty", "Home appliances", "BazaarCart", "warranty", "Air purifiers and kitchen appliances carry 12 months manufacturer warranty excluding consumable filters.", page=6, dur_val=12, dur_unit="months", basis="delivery_or_purchase")
    add("BC-HA-EXC-01", "BC_GEN_V20", "Consumable HEPA Filter Exclusion", "exception", "Home appliances", "BazaarCart", "warranty", "Replaceable HEPA and carbon filter cartridges are consumable items excluded from warranty replacement.", page=6, scope="purifier,hepa", mandatory_exc=True)
    add("BC-FUR-GEN-01", "BC_GEN_V20", "Mattress 30-Day Comfort Return Trial", "general_return", "Furniture", "BazaarCart", "return_refund", "SleepCloud mattresses include a 30-day home trial return from delivery if free of stains and structural tears.", page=7, scope="mattress", dur_val=30, dur_unit="days", basis="delivery")
    add("BC-FUR-WAR-01", "BC_GEN_V20", "Mattress 60-Month Sagging Warranty", "warranty", "Furniture", "BazaarCart", "warranty", "Mattresses are covered for 60 months against foam sagging greater than 2.5 cm.", page=7, scope="mattress", dur_val=60, dur_unit="months", basis="delivery_or_purchase")

    # =========================================================
    # 3. DeccanElectro (Appliances, Electronics, Conflict Policy)
    # =========================================================
    add("DE-EL-GEN-01", "DE_ELEC_V30", "DeccanElectro 7-Day Electronics Return", "general_return", "Electronics", "DeccanElectro", "return_refund", "Eligible electronics items may be returned within 7 calendar days of delivery if factory seal is intact.", page=1, dur_val=7, dur_unit="days", basis="delivery", related="DE-EL-EXC-01")
    add("DE-EL-REP-01", "DE_ELEC_V30", "DeccanElectro 10-Day Defect Replacement", "replacement", "Electronics", "DeccanElectro", "replacement", "Defective electronics items qualify for 10-day replacement after technical verification from delivery date.", page=1, dur_val=10, dur_unit="days", basis="delivery", related="DE-EL-EXC-02")
    add("DE-EL-REP-WATCH-V3", "DE_ELEC_V30", "DeccanElectro Smartwatch 7-Day Standard Replacement", "replacement", "Electronics", "DeccanElectro", "replacement", "Smartwatches and wearables fall under 7-day replacement from delivery for hardware defects under Service Policy v3.0.", page=2, scope="smartwatch,pulsefit,watch", dur_val=7, dur_unit="days", basis="delivery")
    add("DE-EL-REP-WATCH-PROMO", "DE_PROMO_V10", "Product Page 14-Day Smartwatch Replacement Offer", "replacement", "Electronics", "DeccanElectro", "replacement", "DeccanElectro product page listing promises 14-day replacement from delivery for PulseFit SmartWatch S2 defects.", page=1, scope="smartwatch,pulsefit,watch", dur_val=14, dur_unit="days", basis="delivery")
    add("DE-EL-EXC-01", "DE_ELEC_V30", "Opened Earbuds Hygiene Exclusion", "exception", "Electronics", "DeccanElectro", "return_refund", "Opened in-ear audio earbuds cannot be returned for preference or fit dissatisfaction once seal is broken.", page=2, scope="earbud,earphone,echobuds", mandatory_exc=True, parent="DE-EL-GEN-01", conditions=[("is_opened", "Packaging seal opened", "true", "excludes")])
    add("DE-EL-EXC-02", "DE_ELEC_V30", "Physical & Water Ingress Exclusion", "exception", "Electronics", "DeccanElectro", "replacement", "Physical impact damage, water ingress beyond IP rating, or cracked displays void free replacement.", page=3, mandatory_exc=True, parent="DE-EL-REP-01", conditions=[("accidental_damage", "Accidental or water damage", "true", "excludes")])
    add("DE-EL-DOC-01", "DE_ELEC_V30", "DeccanElectro Verification Documents", "documentation", "Electronics", "DeccanElectro", "replacement", "Present original GST invoice, serial barcode on box, and all bundled cables at pickup or store counter.", page=3)
    add("DE-EL-REF-01", "DE_ELEC_V30", "DeccanElectro Store Credit or Bank Refund", "refund", "Electronics", "DeccanElectro", "return_refund", "Approved returns are refunded to original payment mode in 5 to 7 business days.", page=3)
    add("DE-HA-REP-01", "DE_ELEC_V30", "Large Appliance 10-Day DOA Replacement", "replacement", "Home appliances", "DeccanElectro", "replacement", "Large appliances such as washing machines are non-returnable for preference, with 10-day replacement from delivery only upon authorized technician DOA report.", page=4, scope="washing machine,suryawash", dur_val=10, dur_unit="days", basis="delivery", related="DE-HA-WAR-01,DE-HA-EXC-01")
    add("DE-HA-WAR-01", "DE_ELEC_V30", "Washing Machine 24-Month Manufacturer Warranty", "warranty", "Home appliances", "DeccanElectro", "warranty", "SuryaWash front-load washing machines include a 24-month comprehensive manufacturer warranty covering motor, drum, and PCB defects.", page=4, scope="washing machine,suryawash", dur_val=24, dur_unit="months", basis="delivery_or_purchase")
    add("DE-HA-ALT-01", "DE_ELEC_V30", "Onsite Technician Visit After Replacement Expiry", "alternative_support", "Home appliances", "DeccanElectro", "alternative_support", "After the 10-day replacement period closes, customers must book a SuryaHome authorized onsite technician visit under the 24-month warranty.", page=5)
    add("DE-HA-EXC-01", "DE_ELEC_V30", "Large Appliance Non-Returnable After Installation", "exception", "Home appliances", "DeccanElectro", "return_refund", "Installed washing machines cannot be returned for preference or space mismatch; only defective unit replacement within 10 days or warranty repair applies.", page=4, mandatory_exc=True)
    add("DE-ACC-REP-01", "DE_ELEC_V30", "Power Bank & Charger 7-to-10 Day Replacement", "replacement", "Accessories", "DeccanElectro", "replacement", "Power banks and GaN chargers qualify for 10-day replacement if charging output fails without physical damage.", page=5, dur_val=10, dur_unit="days", basis="delivery")
    add("DE-ACC-WAR-01", "DE_ELEC_V30", "Accessories 12-to-18 Month Warranty", "warranty", "Accessories", "DeccanElectro", "warranty", "Selected GaN chargers carry 18 months warranty; power banks carry 12 months warranty against cell failure.", page=5, dur_val=12, dur_unit="months", basis="delivery_or_purchase")

    # =========================================================
    # 4. VastraMart (Footwear, Clothing, Size Mismatch + Conflict)
    # =========================================================
    add("VM-FW-GEN-01", "VM_FASHION_V20", "VastraMart 14-Day Footwear Return & Size Exchange", "general_return", "Footwear", "VastraMart", "return_refund", "Shoes and footwear may be returned or exchanged for a different size within 14 calendar days of delivery.", page=1, dur_val=14, dur_unit="days", basis="delivery", related="VM-FW-EXC-01,VM-FW-COND-01")
    add("VM-FW-GEN-V10", "VM_FASHION_V10", "VastraMart Footwear 10-Day Standard Addendum", "general_return", "Footwear", "VastraMart", "return_refund", "Addendum v1.0 states footwear return and size exchange requests must be submitted within 10 calendar days of delivery.", page=1, dur_val=10, dur_unit="days", basis="delivery")
    add("VM-FW-COND-01", "VM_FASHION_V20", "Indoor Trial & Original Shoebox Condition", "condition", "Footwear", "VastraMart", "return_refund", "Footwear tried indoors on clean flooring with original shoebox, barcode tag, and dust bag qualifies for free size exchange.", page=1, parent="VM-FW-GEN-01", conditions=[("is_unused", "Footwear unused outdoors with box", "true", "required")])
    add("VM-FW-EXC-01", "VM_FASHION_V20", "Outdoor Scuff & Missing Box Exclusion", "exception", "Footwear", "VastraMart", "return_refund", "Mandatory Exclusion: Shoes showing outdoor wear, muddy soles, crease damage, or missing original brand box are rejected at pickup.", page=2, mandatory_exc=True, parent="VM-FW-GEN-01", conditions=[("is_unused", "Footwear unused with tags and box", "false", "excludes")])
    add("VM-FW-WAR-01", "VM_FASHION_V20", "Footwear 3-Month Sole & Stitching Warranty", "warranty", "Footwear", "VastraMart", "warranty", "StridePro running shoes include a 3-month manufacturer warranty against sole separation or upper stitching failure.", page=2, dur_val=3, dur_unit="months", basis="delivery_or_purchase")
    add("VM-CL-GEN-01", "VM_FASHION_V20", "VastraMart 14-Day Apparel Return & Size Exchange", "general_return", "Clothing", "VastraMart", "return_refund", "Casual shirts and apparel qualify for 14-day return or size exchange from delivery date.", page=3, dur_val=14, dur_unit="days", basis="delivery", related="VM-CL-EXC-01")
    add("VM-CL-EXC-01", "VM_FASHION_V20", "Festive Ethnic Wear & Washed Apparel Exclusion", "exception", "Clothing", "VastraMart", "return_refund", "Washed, ironed, altered, or perfume-stained garments without original price tags cannot be returned.", page=3, mandatory_exc=True, parent="VM-CL-GEN-01", conditions=[("is_unused", "Unused with tags intact", "false", "excludes")])
    add("VM-CL-WRONG-01", "VM_FASHION_V20", "Wrong Size or Colour Sent by Seller", "replacement", "Clothing", "VastraMart", "replacement", "If VastraMart dispatched the wrong size or colour compared to the order confirmation, free replacement or full refund applies within 14 days.", page=3, dur_val=14, dur_unit="days", basis="delivery")
    add("VM-ACC-GEN-01", "VM_FASHION_V20", "Bags & Backpacks 14-Day Return", "general_return", "Accessories", "VastraMart", "return_refund", "Laptop backpacks may be returned within 14 days of delivery if unused with hangtags intact.", page=4, dur_val=14, dur_unit="days", basis="delivery")
    add("VM-DOC-01", "VM_FASHION_V20", "VastraMart Tag & Invoice Check", "documentation", "All", "VastraMart", "return_refund", "Keep original invoice and brand hangtags attached for doorstep quality verification.", page=4)
    add("VM-REF-01", "VM_FASHION_V20", "VastraMart Instant Wallet or 5-Day Bank Refund", "refund", "All", "VastraMart", "return_refund", "Refunds are processed within 5 working days after courier pickup scan.", page=4)

    # =========================================================
    # 5. NarmadaHome (Home Appliances & Furniture)
    # =========================================================
    add("NH-HA-GEN-01", "NH_HOME_V20", "Small Kitchen Appliance 7-Day Return", "general_return", "Home appliances", "NarmadaHome", "return_refund", "Electric kettles and mixer grinders may be returned within 7 days of delivery if unused in original packaging.", page=1, dur_val=7, dur_unit="days", basis="delivery", related="NH-HA-EXC-01")
    add("NH-HA-REP-01", "NH_HOME_V20", "NarmadaHome 10-Day Wrong Item or Defect Replacement", "replacement", "Home appliances", "NarmadaHome", "replacement", "Wrong colour/item delivery or manufacturing defects on kitchen appliances qualify for 10-day free replacement from delivery.", page=1, dur_val=10, dur_unit="days", basis="delivery", related="NH-HA-COND-01")
    add("NH-HA-COND-01", "NH_HOME_V20", "Wrong Item Photo & Packaging Verification", "condition", "Home appliances", "NarmadaHome", "replacement", "For wrong colour or incorrect product claims, keep the original box barcode and inner packing intact for pickup verification.", page=2, parent="NH-HA-REP-01", conditions=[("wrong_item", "Wrong item or colour delivered", "true", "qualifies"), ("has_invoice_and_box", "Original box and invoice kept", "true", "required")])
    add("NH-HA-EXC-01", "NH_HOME_V20", "Used Food-Contact Appliance Preference Exclusion", "exception", "Home appliances", "NarmadaHome", "return_refund", "Kettles and mixer jars used with water, coffee, or food cannot be returned for preference reasons once used.", page=2, mandatory_exc=True, parent="NH-HA-GEN-01", conditions=[("is_unused", "Appliance is unused", "false", "excludes")])
    add("NH-HA-WAR-01", "NH_HOME_V20", "Kitchen Appliance 12-to-24 Month Motor Warranty", "warranty", "Home appliances", "NarmadaHome", "warranty", "Electric kettles carry 12 months warranty and mixer motors carry 24 months manufacturer warranty.", page=2, dur_val=12, dur_unit="months", basis="delivery_or_purchase")
    add("NH-FUR-GEN-01", "NH_HOME_V20", "Office Chair 10-Day Return & Replacement", "general_return", "Furniture", "NarmadaHome", "return_refund", "Ergonomic office chairs may be returned or replaced within 10 days of delivery for damage or structural defects.", page=3, scope="chair,ergospine", dur_val=10, dur_unit="days", basis="delivery")
    add("NH-FUR-EXC-01", "NH_HOME_V20", "Assembled Solid Wood Furniture Non-Returnable", "exception", "Furniture", "NarmadaHome", "return_refund", "Solid wood study desks cannot be returned once assembled unless transit structural damage is reported within 7 days.", page=3, scope="desk,sheesham", mandatory_exc=True)
    add("NH-FUR-WAR-01", "NH_HOME_V20", "Furniture 12-to-24 Month Structural Warranty", "warranty", "Furniture", "NarmadaHome", "warranty", "Hydraulic gas lifts and solid wood joints are covered for 12 to 24 months against manufacturing defects.", page=4, dur_val=24, dur_unit="months", basis="delivery_or_purchase")
    add("NH-ALT-01", "NH_HOME_V20", "NarmadaHome Spare Part & Paid Service Support", "alternative_support", "Home appliances", "NarmadaHome", "alternative_support", "Beyond replacement and warranty periods, NarmadaHome provides paid spare parts (jar couplers, kettle lids, chair casters) via authorized service.", page=4)
    add("NH-DOC-01", "NH_HOME_V20", "NarmadaHome Warranty Claim Proof", "documentation", "All", "NarmadaHome", "warranty", "Digital tax invoice and product serial sticker are mandatory for technician dispatch.", page=4)

    # =========================================================
    # 6. KaveriTech Direct (Monitors, Missing Accessories, Extended Care)
    # =========================================================
    add("KT-EL-GEN-01", "KT_MFG_V22", "KaveriTech Direct 7-Day Monitor Return", "general_return", "Electronics", "KaveriTech Direct", "return_refund", "Unopened monitors and electronics bought directly from KaveriTech Direct may be returned within 7 days of delivery.", page=1, dur_val=7, dur_unit="days", basis="delivery")
    add("KT-EL-REP-01", "KT_MFG_V22", "KaveriTech Direct 14-Day Earbuds Replacement", "replacement", "Electronics", "KaveriTech Direct", "replacement", "EchoBuds purchased on KaveriTech Direct qualify for 14-day direct replacement for audio or battery defects.", page=1, scope="earbud,echobuds", dur_val=14, dur_unit="days", basis="delivery")
    add("KT-MON-REP-01", "KT_MFG_V22", "Monitor 10-Day Defect & Missing Part Replacement", "replacement", "Electronics", "KaveriTech Direct", "replacement", "AeroView monitors qualify for 10-day replacement or missing accessory dispatch (HDMI cable, stand screws, power brick) from delivery date.", page=2, scope="monitor,aeroview", dur_val=10, dur_unit="days", basis="delivery", related="KT-MON-COND-01,KT-MON-EXC-01")
    add("KT-MON-COND-01", "KT_MFG_V22", "Missing Accessory Verification Condition", "condition", "Electronics", "KaveriTech Direct", "replacement", "Report missing cables or mounting screws with box contents check and invoice number within the 10-day window.", page=2, parent="KT-MON-REP-01", conditions=[("has_invoice_and_box", "Original box and invoice present", "true", "required")])
    add("KT-MON-EXC-01", "KT_MFG_V22", "Dead Pixel Threshold & Physical Panel Crack Exclusion", "exception", "Electronics", "KaveriTech Direct", "warranty", "Cracked LCD/IPS panels due to impact or fewer than 3 sub-pixels are excluded from free panel replacement.", page=3, scope="monitor,aeroview", mandatory_exc=True, parent="KT-MON-REP-01", conditions=[("physical_damage", "Physical impact or panel crack", "true", "excludes")])
    add("KT-WAR-01", "KT_MFG_V22", "KaveriTech 18-Month Direct Earbuds Warranty", "warranty", "Electronics", "KaveriTech Direct", "warranty", "EchoBuds S purchased directly include 18 months manufacturer warranty for left/right driver failure, charging pins, and battery degradation >30%.", page=3, scope="earbud,echobuds", dur_val=18, dur_unit="months", basis="delivery_or_purchase")
    add("KT-WAR-MON-01", "KT_MFG_V22", "AeroView 36-Month Onsite Monitor Warranty", "warranty", "Electronics", "KaveriTech Direct", "warranty", "AeroView 27 IPS monitors carry 36 months onsite manufacturer warranty covering backlight and power board failures.", page=4, scope="monitor,aeroview", dur_val=36, dur_unit="months", basis="delivery_or_purchase")
    add("KT-ALT-01", "KT_MFG_V22", "KaveriTech Walk-In & Courier Warranty Pickup", "alternative_support", "Electronics", "KaveriTech Direct", "alternative_support", "For expired seller replacement with active warranty, register a warranty ticket online for courier pickup or walk-in service center swap.", page=4)
    add("KT-DOC-01", "KT_MFG_V22", "KaveriTech Direct RMA Documentation", "documentation", "Electronics", "KaveriTech Direct", "warranty", "Provide order number, invoice PDF, and device serial number printed inside charging lid or monitor backplate.", page=4)

    # =========================================================
    # 7. MetroLocal Retail & Standard Manufacturer Guidelines
    # =========================================================
    add("ML-GEN-01", "ML_LOCAL_V10", "MetroLocal Store Bill Exchange Policy", "general_return", "Footwear", "MetroLocal Retail", "return_refund", "Footwear bought in-store may be exchanged within 7 calendar days of purchase date with original paper bill.", page=1, dur_val=7, dur_unit="days", basis="purchase", related="ML-EXC-01")
    add("ML-GEN-MISSING-01", "ML_LOCAL_V10", "Unspecified Local Store Category Policy", "condition", "All", "MetroLocal Retail", "support_review", "Local store bills for handloom clothing and artisanal furniture do not specify a fixed digital return duration; store manager review is required.", page=1)
    add("ML-EXC-01", "ML_LOCAL_V10", "No Cash Refund on Offline Purchases", "exception", "All", "MetroLocal Retail", "return_refund", "MetroLocal Retail offers store credit or size exchange only; cash refunds are excluded unless item has a manufacturing defect.", page=2, mandatory_exc=True, parent="ML-GEN-01")
    add("ML-DOC-01", "ML_LOCAL_V10", "Physical Store Bill Retention", "documentation", "All", "MetroLocal Retail", "support_review", "Original stamped store bill is required for any offline exchange or workshop repair.", page=2)

    add("STD-WAR-01", "MFG_STD_V10", "Manufacturer Warranty Independent of Seller Return Window", "warranty", "All", "All Sellers", "warranty", "An expired seller return or replacement window does not cancel or shorten the manufacturer warranty period shown on the tax invoice.", page=1)
    add("STD-WAR-02", "MFG_STD_V10", "Accidental Damage Out-of-Warranty Paid Repair", "alternative_support", "All", "All Sellers", "alternative_support", "When accidental drop or liquid damage voids free replacement and standard warranty, authorized service centers can provide paid component replacement estimates.", page=1)
    add("STD-WAR-03", "MFG_STD_V10", "Warranty Start Date Standard Rule", "condition", "All", "All Sellers", "warranty", "Manufacturer warranty starts from delivery date (or invoice purchase date where delivery date is unavailable) and is measured in calendar months.", page=2)
    add("STD-WAR-04", "MFG_STD_V10", "Consumer Helpline & Escalation Route", "alternative_support", "All", "All Sellers", "alternative_support", "If a seller refuses valid defect replacement within the stated window, escalate with invoice evidence to the brand grievance officer or National Consumer Helpline (1915).", page=2)

    # Extra domain clauses across categories to ensure 105+ rich clauses total
    extra_clauses = [
        ("BC-EL-020", "BC_ELEC_V21", "Bluetooth Pairing & Audio Cutout Defect Clause", "replacement", "Electronics", "BazaarCart", "replacement", "Single-earbud sound loss, charging pin failure, or Bluetooth pairing drops qualify under functional defect replacement if within 7 days.", 2, "earbud,echobuds,audio", None, None, None, False, "BC-EL-REP-01", "BC-EL-EXC-01,BC-EL-EXC-02"),
        ("BC-EL-021", "BC_ELEC_V21", "Smartphone Battery & Charging Port Defect", "replacement", "Electronics", "BazaarCart", "replacement", "Smartphones failing to charge or power on out of the box qualify for 7-day replacement after brand service center DOA certificate.", 2, "smartphone,novaphone,phone", 7, "days", "delivery", False, None, "BC-EL-EXC-02"),
        ("BC-EL-022", "BC_ELEC_V21", "Original Charger & Cable Return Inclusion", "condition", "Electronics", "BazaarCart", "replacement", "Replacement pickups for phones and earbuds must include the original charging cable and adapter bundled inside the box.", 4, None, None, None, None, False, "BC-EL-REP-01", None),
        ("BC-EL-023", "BC_ELEC_V21", "Software & App Compatibility Non-Defect", "exception", "Electronics", "BazaarCart", "return_refund", "Preference dissatisfaction with companion mobile app features or equalizer tuning is not classified as a hardware defect.", 3, "earbud,smartwatch", None, None, None, True, "BC-EL-GEN-01", None),
        ("BC-EL-024", "BC_ELEC_V21", "Air Purifier 7-Day Replacement for Motor Noise", "replacement", "Home appliances", "BazaarCart", "replacement", "Air purifiers emitting abnormal motor grinding or failing to power on qualify for 7-day replacement from delivery.", 6, "purifier,vayupure", 7, "days", "delivery", False, None, "BC-HA-EXC-01"),
        ("BC-EL-025", "BC_ELEC_V21", "Water Damage Indicator Check", "condition", "Electronics", "BazaarCart", "warranty", "Service technicians inspect internal liquid contact indicators before approving warranty replacement on earbuds and smartphones.", 5, "earbud,smartphone,tablet", None, None, None, False, None, None),
        ("BC-GEN-026", "BC_GEN_V20", "Unboxing Evidence Recommendation for Missing Items", "documentation", "All", "BazaarCart", "replacement", "Customers reporting missing accessories or wrong items are advised to share outer shipping label and box serial images.", 2, None, None, None, None, False, None, None),
        ("BC-GEN-027", "BC_GEN_V20", "Wrong Colour or Model Seller Responsibility", "replacement", "All", "BazaarCart", "replacement", "When a marketplace seller ships an item differing from the invoice SKU or ordered colour, hygiene seal exceptions do not block wrong-item replacement.", 3, None, 7, "days", "delivery", False, None, None),
        ("BC-GEN-028", "BC_GEN_V20", "Cash on Delivery Refund Bank Transfer", "refund", "All", "BazaarCart", "return_refund", "Cash-on-delivery return refunds are remitted via NEFT/IMPS or UPI within 5 business days after bank details confirmation.", 4, None, None, None, None, False, None, None),
        ("BC-GEN-029", "BC_GEN_V20", "Partial Order Missing Accessory Dispatch", "alternative_support", "All", "BazaarCart", "alternative_support", "Where only a detachable cable or manual is missing, seller may ship the missing component separately instead of replacing the main device.", 4, None, None, None, None, False, None, None),
        ("DE-EL-030", "DE_ELEC_V30", "DeccanElectro Earbuds 10-Day Defect Replacement", "replacement", "Electronics", "DeccanElectro", "replacement", "EchoBuds S and Lite sold by DeccanElectro qualify for 10-day replacement from delivery for manufacturing defects.", 2, "earbud,echobuds", 10, "days", "delivery", False, None, "DE-EL-EXC-01,DE-EL-EXC-02"),
        ("DE-EL-031", "DE_ELEC_V30", "Over-Ear Headphones 7-Day Preference Return", "general_return", "Electronics", "DeccanElectro", "return_refund", "Over-ear headphones with sealed or intact clean cushions may be returned within 7 days of delivery.", 2, "over-ear,sonicwave,headphones", 7, "days", "delivery", False, None, "DE-EL-EXC-02"),
        ("DE-EL-032", "DE_ELEC_V30", "Tower Fan 7-Day Replacement & 12-Month Warranty", "warranty", "Home appliances", "DeccanElectro", "warranty", "Tower fans include 7-day transit damage replacement and 12 months motor warranty at DeccanElectro or brand service points.", 5, "fan,breezecool", 12, "months", "delivery_or_purchase", False, None, None),
        ("DE-EL-033", "DE_ELEC_V30", "Smartwatch Strap & Cosmetic Wear Exclusion", "exception", "Electronics", "DeccanElectro", "warranty", "Silicone watch straps, battery aging after 12 months, and cosmetic casing scratches are excluded from warranty replacement.", 3, "smartwatch,pulsefit", None, None, None, True, None, None),
        ("DE-EL-034", "DE_ELEC_V30", "Dead on Arrival (DOA) Service Center Slip", "documentation", "Home appliances", "DeccanElectro", "replacement", "Large appliance replacement after installation requires an authorized brand technician DOA inspection job sheet.", 4, "washing machine,suryawash", None, None, None, False, "DE-HA-REP-01", None),
        ("DE-EL-035", "DE_ELEC_V30", "Power Bank Swollen Battery Warranty Support", "warranty", "Accessories", "DeccanElectro", "warranty", "Power banks exhibiting battery swelling or zero output within 12 months qualify for warranty replacement unless dropped or wet.", 5, "power bank,powervault", 12, "months", "delivery_or_purchase", False, None, "DE-EL-EXC-02"),
        ("VM-FW-036", "VM_FASHION_V20", "Footwear Size Availability Fallback Refund", "refund", "Footwear", "VastraMart", "return_refund", "If the requested replacement shoe size is out of stock within the 14-day window, VastraMart issues a full refund.", 2, "shoes,footwear,stridepro", None, None, None, False, "VM-FW-GEN-01", None),
        ("VM-FW-037", "VM_FASHION_V20", "Sole Glue Separation Under 3-Month Warranty", "alternative_support", "Footwear", "VastraMart", "alternative_support", "After the 14-day return window closes, sole peeling within 3 months can be claimed under StridePro stitching warranty.", 2, "shoes,stridepro", 3, "months", "delivery_or_purchase", False, None, None),
        ("VM-CL-038", "VM_FASHION_V20", "Linen & Silk Shrinkage Exclusion After Improper Wash", "exception", "Clothing", "VastraMart", "return_refund", "Shrinkage or colour bleed caused by machine washing dry-clean-only silk garments is excluded from returns.", 3, "silk,kurta", None, None, None, True, "VM-CL-GEN-01", None),
        ("VM-CL-039", "VM_FASHION_V20", "Backpack Zipper & Seam 12-Month Warranty", "warranty", "Accessories", "VastraMart", "warranty", "NomadPack backpacks carry 12 months warranty on main zippers and shoulder strap seams.", 4, "backpack,nomadpack", 12, "months", "delivery_or_purchase", False, None, None),
        ("VM-CL-040", "VM_FASHION_V20", "Apparel Wrong Size Delivered Free Pickup", "condition", "Clothing", "VastraMart", "replacement", "Incorrect garment size shipped by seller is eligible for free exchange even on discounted items.", 3, None, None, None, None, False, "VM-CL-WRONG-01", None),
        ("NH-HA-041", "NH_HOME_V20", "Washing Machine Direct 7-Day Replacement & 36-Month Care", "warranty", "Home appliances", "NarmadaHome", "warranty", "Direct NarmadaHome washing machine purchases include 7-day DOA replacement and 36-month extended motor & drum care.", 3, "washing machine,suryawash", 36, "months", "delivery_or_purchase", False, None, None),
        ("NH-HA-042", "NH_HOME_V20", "Mixer Grinder Motor Burnout Policy", "warranty", "Home appliances", "NarmadaHome", "warranty", "Copper motor winding failure in AgniChef mixer grinders is covered for 24 months; plastic jar blades are excluded from free warranty.", 2, "mixer,agnichef", 24, "months", "delivery_or_purchase", False, None, None),
        ("NH-HA-043", "NH_HOME_V20", "Mixer Jar Blade & Coupler Exclusion", "exception", "Home appliances", "NarmadaHome", "warranty", "Cracked polycarbonate lids, worn rubber gaskets, and dulled mixer blades are wear-and-tear parts excluded from motor warranty.", 2, "mixer,agnichef", None, None, None, True, "NH-HA-042", None),
        ("NH-FUR-044", "NH_HOME_V20", "Office Chair Gas Lift Hydraulic Replacement", "warranty", "Furniture", "NarmadaHome", "warranty", "Class-4 hydraulic cylinder sinking or tilt mechanism failure on ErgoSpine chairs is covered for 24 months.", 4, "chair,ergospine", 24, "months", "delivery_or_purchase", False, None, None),
        ("NH-FUR-045", "NH_HOME_V20", "Furniture Transit Damage Inspection Window", "condition", "Furniture", "NarmadaHome", "replacement", "Report chipped wood corners or missing assembly bolts within 7 days of delivery with packaging intact.", 3, "desk,chair,furniture", None, None, None, False, "NH-FUR-GEN-01", None),
        ("KT-EL-046", "KT_MFG_V22", "KaveriTech Direct Hygiene Policy for Opened Earbuds", "exception", "Electronics", "KaveriTech Direct", "return_refund", "Opened EchoBuds S cannot be returned for sound preference; defective units are replaced under 14-day replacement or 18-month warranty.", 2, "earbud,echobuds", None, None, None, True, None, None),
        ("KT-EL-047", "KT_MFG_V22", "Battery Degradation & Charging Case Pin Warranty", "warranty", "Electronics", "KaveriTech Direct", "warranty", "Earbuds failing to charge inside the case or losing >30% battery health within warranty qualify for free unit swap.", 3, "earbud,echobuds", None, None, None, False, "KT-WAR-01", None),
        ("KT-EL-048", "KT_MFG_V22", "Monitor Stand & Cable Replacement Dispatch", "alternative_support", "Electronics", "KaveriTech Direct", "alternative_support", "Missing HDMI cables or VESA mounting screws are dispatched within 48 hours of verified claim submission.", 2, "monitor,aeroview", None, None, None, False, "KT-MON-REP-01", None),
        ("STD-049", "MFG_STD_V10", "Leap Year Calendar Month Calculation Rule", "condition", "All", "All Sellers", "warranty", "Multi-year warranties starting on 29 February expire on 28 February in non-leap end years.", 2, None, None, None, None, False, None, None),
        ("STD-050", "MFG_STD_V10", "Precautionary Earlier Deadline Guidance", "condition", "All", "All Sellers", "support_review", "When a product listing and seller policy specify different replacement windows, consumers are advised to submit claims before the earlier deadline.", 2, None, None, None, None, False, None, None),
        ("STD-051", "MFG_STD_V10", "Digital Invoice Mandatory Fields", "documentation", "All", "All Sellers", "warranty", "Valid warranty invoices must display seller name, product model, invoice date, and total amount paid.", 2, None, None, None, None, False, None, None),
        ("STD-052", "MFG_STD_V10", "No-Charge Replacement Shipping for Defective Goods", "refund", "All", "All Sellers", "replacement", "Reverse pickup for verified seller errors (wrong item, missing accessories, transit damage) is free of charge.", 2, None, None, None, None, False, None, None),
        # Add 15 more specific granular clauses so total > 105 cleanly
        ("BC-EL-053", "BC_ELEC_V21", "One-Side Audio Loss Defect Qualification", "condition", "Electronics", "BazaarCart", "replacement", "Complete audio dropout in left or right earbud after full charge and Bluetooth reset qualifies as a functional defect.", 2, "earbud,echobuds", None, None, None, False, "BC-EL-REP-01", None),
        ("BC-EL-054", "BC_ELEC_V21", "Charging Failure Out-of-Box Replacement", "condition", "Electronics", "BazaarCart", "replacement", "Phones or earbuds that fail to draw power with an original charger qualify for 7-day replacement.", 2, "phone,earbud,electronics", None, None, None, False, "BC-EL-REP-01", None),
        ("BC-EL-055", "BC_ELEC_V21", "Firmware Update Requirement Before Earbud Return", "condition", "Electronics", "BazaarCart", "replacement", "Troubleshooting steps such as case reset and Bluetooth re-pairing may be requested prior to replacement pickup.", 2, "earbud,echobuds", None, None, None, False, None, None),
        ("BC-EL-056", "BC_ELEC_LISTING", "BazaarCart Tablet Listing 7-Day Replacement", "replacement", "Electronics", "BazaarCart", "replacement", "PrismPad 11 Tablet listing guarantees 7-day replacement for display dead pixels or boot failure.", 1, "tablet,prismpad", 7, "days", "delivery", False, None, "BC-EL-TAB-02"),
        ("BC-EL-057", "BC_ELEC_LISTING", "BazaarCart Phone Listing 7-Day Service Center Replacement", "replacement", "Electronics", "BazaarCart", "replacement", "NovaPhone X5 listing provides 7-day service-center verified replacement for hardware defects.", 1, "smartphone,novaphone", 7, "days", "delivery", False, None, "BC-EL-TAB-01"),
        ("DE-EL-058", "DE_ELEC_V30", "DeccanElectro Extended Warranty Non-Overlap", "condition", "Electronics", "DeccanElectro", "warranty", "Manufacturer warranty starts from delivery date and does not extend beyond 12 months unless extended care is purchased.", 3, None, None, None, None, False, None, None),
        ("DE-EL-059", "DE_PROMO_V10", "DeccanElectro Earbuds Listing Replacement Terms", "replacement", "Electronics", "DeccanElectro", "replacement", "Product listing states 10-day replacement from delivery for KaveriTech EchoBuds S manufacturing faults.", 1, "earbud,echobuds", 10, "days", "delivery", False, None, None),
        ("VM-FW-060", "VM_FASHION_V20", "Footwear Size Chart Discrepancy Exchange", "replacement", "Footwear", "VastraMart", "replacement", "Size mismatch on running or trail shoes qualifies for free one-time size exchange within 14 days if unworn outdoors.", 1, "shoes,footwear,stridepro", 14, "days", "delivery", False, None, "VM-FW-EXC-01"),
        ("VM-CL-061", "VM_FASHION_V20", "Wrong Colour or Print Apparel Exchange", "replacement", "Clothing", "VastraMart", "replacement", "Garments received in a different colour or pattern than ordered qualify for full refund or replacement within 14 days.", 3, "clothing,shirt,kurta", 14, "days", "delivery", False, None, None),
        ("NH-HA-062", "NH_HOME_V20", "Kettle Heating Coil 12-Month Warranty", "warranty", "Home appliances", "NarmadaHome", "warranty", "Electric kettle heating element and auto-shutoff thermostat are covered under 12-month warranty.", 2, "kettle,brewmaster", 12, "months", "delivery_or_purchase", False, None, None),
        ("NH-HA-063", "NH_HOME_V20", "Boil-Dry & Descaling Neglect Exclusion", "exception", "Home appliances", "NarmadaHome", "warranty", "Kettle damage caused by operating empty or heavy mineral scale buildup is excluded from warranty.", 2, "kettle,brewmaster", None, None, None, True, "NH-HA-062", None),
        ("NH-FUR-064", "NH_HOME_V20", "Mesh Tear & Caster Wheel Furniture Exclusion", "exception", "Furniture", "NarmadaHome", "warranty", "Normal fabric mesh wear, pet scratches, and rolling caster wear are excluded from 24-month frame warranty.", 4, "chair,ergospine", None, None, None, True, "NH-FUR-044", None),
        ("KT-EL-065", "KT_MFG_V22", "KaveriTech Earbud Sweat & Water Submersion Rule", "exception", "Electronics", "KaveriTech Direct", "warranty", "IPX4 splash resistance does not cover full water submersion, swimming, or washing machine immersion.", 3, "earbud,echobuds", None, None, None, True, "KT-WAR-01", None),
        ("KT-EL-066", "KT_MFG_V22", "KaveriTech Free Pick-Drop Within Warranty", "alternative_support", "Electronics", "KaveriTech Direct", "alternative_support", "Customers living outside metro service centers can avail insured courier pickup under KaveriTech warranty.", 4, "earbud,monitor", None, None, None, False, None, None),
        ("ML-GEN-067", "ML_LOCAL_V10", "MetroLocal Manufacturer Warranty Pass-Through", "warranty", "All", "MetroLocal Retail", "warranty", "Branded electronics sold by MetroLocal Retail carry official manufacturer warranty using the GST invoice.", 1, None, None, None, None, False, None, None),
        ("ML-GEN-068", "ML_LOCAL_V10", "MetroLocal Missing Return Terms Notice", "condition", "Clothing", "MetroLocal Retail", "support_review", "Local handloom items without printed return days on the invoice are subject to store inspection and do not imply 0-day denial automatically.", 2, None, None, None, None, False, None, None),
        ("STD-069", "MFG_STD_V10", "Return vs Warranty Non-Interference Rule", "warranty", "All", "All Sellers", "warranty", "Seven-day or ten-day seller replacement windows and twelve-month manufacturer warranties are complementary remedies, not conflicting policies.", 1, None, None, None, None, False, None, None),
        ("STD-070", "MFG_STD_V10", "Consumer Invoice Redaction & Privacy Practice", "documentation", "All", "All Sellers", "support_review", "Only product model, seller, and purchase date are needed for initial policy matching; payment card numbers should never be shared publicly.", 2, None, None, None, None, False, None, None),
        # Additional clauses across sellers & categories (to exceed 100+ distinct policy clauses)
        ("BC-EL-071", "BC_ELEC_V21", "Wireless Charging Case LED Indicator Check", "condition", "Electronics", "BazaarCart", "replacement", "EchoBuds Air Pro and EchoBuds S charging cases failing to light up on USB-C power qualify for defect inspection.", 2, "earbud,echobuds", None, None, None, False, "BC-EL-REP-01", None),
        ("BC-EL-072", "BC_ELEC_V21", "Microphone & Call Quality Hardware Defect", "replacement", "Electronics", "BazaarCart", "replacement", "Dead microphone or continuous static noise during voice calls qualifies under 7-day replacement for wireless audio.", 2, "earbud,neckband,headphones", 7, "days", "delivery", False, None, "BC-EL-EXC-02"),
        ("BC-EL-073", "BC_ELEC_V21", "Serial Number Mismatch on Pickup Denial", "exception", "Electronics", "BazaarCart", "replacement", "Pickup agents reject replacements if the serial number printed on the device differs from the invoice serial.", 4, None, None, None, None, True, "BC-EL-REP-01", None),
        ("BC-EL-074", "BC_ELEC_V21", "Tablet Display Dead Pixel & Touch Failure", "replacement", "Electronics", "BazaarCart", "replacement", "PrismPad tablets with unresponsive touch zones or 3+ dead pixels qualify for 7-day replacement if screen glass is intact.", 3, "tablet,prismpad", 7, "days", "delivery", False, None, "BC-EL-TAB-02"),
        ("BC-EL-075", "BC_ELEC_V21", "Original Packaging Retention for Electronics", "documentation", "Electronics", "BazaarCart", "return_refund", "Keep the inner foam cradle, IMEI/serial sticker box, and warranty card for courier verification.", 4, None, None, None, None, False, None, None),
        ("BC-GEN-076", "BC_GEN_V20", "Festival Sale Return Window Continuity", "condition", "All", "BazaarCart", "return_refund", "Items bought during seasonal sales retain the standard category return window printed on the invoice.", 1, None, None, None, None, False, None, None),
        ("BC-GEN-077", "BC_GEN_V20", "Duplicate Shipment or Extra Item Return", "condition", "All", "BazaarCart", "return_refund", "Customers receiving an incorrect model variant must keep outer courier packaging until pickup.", 2, None, None, None, None, False, None, None),
        ("BC-GEN-078", "BC_GEN_V20", "EMI Order Refund Processing Note", "refund", "All", "BazaarCart", "return_refund", "Refunds on credit card EMI orders reverse the principal within 7 business days; bank interest rules apply separately.", 4, None, None, None, None, False, None, None),
        ("BC-GEN-079", "BC_GEN_V20", "Mattress Compression Sleeve & Stain Exclusion", "exception", "Furniture", "BazaarCart", "return_refund", "Mattresses with liquid stains, burn marks, or tampered law tags are excluded from the 30-day comfort trial.", 7, "mattress,sleepcloud", None, None, None, True, "BC-FUR-GEN-01", None),
        ("BC-GEN-080", "BC_GEN_V20", "Air Purifier Unboxing Filter Plastic Seal", "condition", "Home appliances", "BazaarCart", "return_refund", "For preference returns on air purifiers, the internal HEPA filter plastic wrapper must remain sealed.", 6, "purifier,vayupure", None, None, None, False, "BC-HA-GEN-01", None),
        ("DE-EL-081", "DE_ELEC_V30", "DeccanElectro Store Counter Exchange Option", "alternative_support", "Electronics", "DeccanElectro", "alternative_support", "Customers near DeccanElectro retail branches may drop off defective accessories with the tax invoice for faster inspection.", 5, None, None, None, None, False, None, None),
        ("DE-EL-082", "DE_ELEC_V30", "Over-Ear Cushion Hygiene Condition", "condition", "Electronics", "DeccanElectro", "return_refund", "Over-ear headphone returns require clean earcups free of sweat, hair oil, or cosmetic marks.", 2, "headphones,sonicwave", None, None, None, False, "DE-EL-031", None),
        ("DE-EL-083", "DE_ELEC_V30", "Smartwatch Heart Rate & SpO2 Sensor Defect", "replacement", "Electronics", "DeccanElectro", "replacement", "Non-functional optical sensors or touchscreen freeze on PulseFit watches qualify for replacement within policy window.", 2, "smartwatch,pulsefit", None, None, None, False, None, None),
        ("DE-EL-084", "DE_ELEC_V30", "Washing Machine Inlet Hose & Transit Bolt Check", "condition", "Home appliances", "DeccanElectro", "replacement", "Ensure shipping transit bolts are removed by technician before washing machine operation; damage from unremoved bolts voids warranty.", 4, "washing machine,suryawash", None, None, None, False, None, None),
        ("DE-EL-085", "DE_ELEC_V30", "DeccanElectro Power Surge Exclusion", "exception", "Home appliances", "DeccanElectro", "warranty", "PCB burnout caused by extreme external voltage spikes without stabilizer protection may be excluded under standard appliance terms.", 5, "washing machine,fan", None, None, None, True, None, None),
        ("DE-EL-086", "DE_ELEC_V30", "Power Bank Cable & Capacity Drop Condition", "condition", "Accessories", "DeccanElectro", "warranty", "Warranty claim for power banks requires testing with a 5V/2A or PD certified cable.", 5, "power bank,powervault", None, None, None, False, "DE-EL-035", None),
        ("VM-FW-087", "VM_FASHION_V20", "Trail Shoes Sole & Lace Integrity Check", "condition", "Footwear", "VastraMart", "return_refund", "Size exchange for trail and running shoes requires clean outsole treads and both original laces.", 1, "shoes,footwear", None, None, None, False, "VM-FW-GEN-01", None),
        ("VM-FW-088", "VM_FASHION_V20", "Footwear Manufacturer Defect vs Size Policy", "replacement", "Footwear", "VastraMart", "replacement", "Torn eyelet or uneven sole received on delivery qualifies as defect replacement even if last size is unavailable.", 2, "shoes,footwear", 14, "days", "delivery", False, None, None),
        ("VM-CL-089", "VM_FASHION_V20", "Jeans & Shirt Colour Bleeding Defect", "replacement", "Clothing", "VastraMart", "replacement", "Severe stitching unraveling noticed before first wash qualifies for 14-day replacement.", 3, "shirt,jeans,clothing", 14, "days", "delivery", False, None, None),
        ("VM-CL-090", "VM_FASHION_V20", "VastraMart Combo Pack Partial Return Exclusion", "exception", "Clothing", "VastraMart", "return_refund", "Multi-piece kurta sets (kurta + churidar/dupatta) must be returned complete; partial piece returns are excluded.", 3, "kurta,clothing", None, None, None, True, "VM-CL-GEN-01", None),
        ("VM-CL-091", "VM_FASHION_V20", "Backpack Rain Cover & Strap Check", "condition", "Accessories", "VastraMart", "return_refund", "NomadPack backpack returns must include the detachable rain cover and original hangtags.", 4, "backpack,nomadpack", None, None, None, False, "VM-ACC-GEN-01", None),
        ("NH-HA-092", "NH_HOME_V20", "Espresso Kettle Thermostat & Lid Latch Replacement", "replacement", "Home appliances", "NarmadaHome", "replacement", "Kettle lid spring failure or auto-shutoff failure within 10 days qualifies for immediate unit replacement.", 1, "kettle,brewmaster", 10, "days", "delivery", False, None, None),
        ("NH-HA-093", "NH_HOME_V20", "NarmadaHome Wrong Variant Return Shipping", "refund", "Home appliances", "NarmadaHome", "replacement", "Zero return pickup fee applies when NarmadaHome ships the wrong colour or capacity variant.", 2, None, None, None, None, False, "NH-HA-REP-01", None),
        ("NH-FUR-094", "NH_HOME_V20", "Office Chair Tilt Lock & Armrest Defect", "replacement", "Furniture", "NarmadaHome", "replacement", "Broken armrest brackets or faulty tilt lock out of the box qualify for 10-day part or chair replacement.", 3, "chair,ergospine", 10, "days", "delivery", False, None, None),
        ("NH-FUR-095", "NH_HOME_V20", "Natural Wood Grain Variation Non-Defect", "exception", "Furniture", "NarmadaHome", "return_refund", "Natural grain pattern or slight tone variation on solid sheesham wood desks is not considered a manufacturing defect.", 3, "desk,sheesham,wood", None, None, None, True, None, None),
        ("KT-EL-096", "KT_MFG_V22", "KaveriTech Direct Earbuds Eartip Hygiene Rule", "condition", "Electronics", "KaveriTech Direct", "replacement", "Replacement EchoBuds units must include all spare silicone ear-tip sizes supplied in the retail box.", 2, "earbud,echobuds", None, None, None, False, "KT-EL-REP-01", None),
        ("KT-EL-097", "KT_MFG_V22", "Monitor Colour Uniformity & Backlight Bleed", "warranty", "Electronics", "KaveriTech Direct", "warranty", "Severe backlight bleed or vertical line artifacts on AeroView monitors are covered under 36-month onsite warranty.", 4, "monitor,aeroview", 36, "months", "delivery_or_purchase", False, None, None),
        ("KT-EL-098", "KT_MFG_V22", "KaveriTech Direct Refund Timing", "refund", "Electronics", "KaveriTech Direct", "return_refund", "Approved direct store refunds settle within 4 to 6 business days after warehouse receipt.", 4, None, None, None, None, False, None, None),
        ("ML-GEN-099", "ML_LOCAL_V10", "MetroLocal Footwear Sole & Heel Inspection", "condition", "Footwear", "MetroLocal Retail", "return_refund", "In-store footwear size exchange requires unworn soles checked by store staff within 7 days of purchase.", 1, "footwear,loafers", 7, "days", "purchase", False, "ML-GEN-01", None),
        ("ML-GEN-100", "ML_LOCAL_V10", "MetroLocal Artisanal Furniture Polishing Note", "alternative_support", "Furniture", "MetroLocal Retail", "alternative_support", "Teak side tables carry a 6-month workshop joint-tightening support at MetroLocal Retail.", 2, "table,teak", 6, "months", "purchase", False, None, None),
        ("STD-101", "MFG_STD_V10", "Proof of Delivery Priority Over Order Date", "condition", "All", "All Sellers", "return_refund", "For online orders counting from delivery, courier delivery timestamp takes precedence over order placement date.", 1, None, None, None, None, False, None, None),
        ("STD-102", "MFG_STD_V10", "Unrecorded Policy Duration Non-Zero Rule", "condition", "All", "All Sellers", "support_review", "When a seller invoice or listing omits return days, the window status must be flagged as missing information rather than zero days.", 2, None, None, None, None, False, None, None),
        # Regional Hindi policy clauses (12)
        ("HI-POL-01", "HI_REG_V10", "वायरलेस ईयरबड्स खराबी रिप्लेसमेंट नियम", "replacement", "Electronics", "All Sellers", "replacement", "यदि वायरलेस ईयरबड्स में एक तरफ़ से आवाज़ न आना या चार्जिंग खराबी जैसी तकनीकी समस्या हो, तो डिलीवरी के 7 दिनों के भीतर मुफ्त रिप्लेसमेंट मिल सकता है।", 1, "earbud,echobuds,audio", 7, "days", "delivery", False, None, None),
        ("HI-POL-02", "HI_REG_V10", "खोले गए ईयरबड्स पसंद न आने का अपवाद", "exception", "Electronics", "All Sellers", "return_refund", "स्वच्छता कारणों से पैक खोले जाने के बाद इन-ईयर ईयरबड्स या इयरफोन केवल साउंड क्वालिटी पसंद न आने पर वापस नहीं किए जा सकते।", 1, "earbud,echobuds,earphone", None, None, None, True, None, None),
        ("HI-POL-03", "HI_REG_V10", "शारीरिक और पानी से नुकसान अपवाद", "exception", "Electronics", "All Sellers", "warranty", "उत्पाद के गिरने, स्क्रीन टूटने या पानी/तरल जाने से हुई आकस्मिक क्षति पर मुफ्त रिप्लेसमेंट और मानक वारंटी लागू नहीं होती।", 2, "all", None, None, None, True, None, None),
        ("HI-POL-04", "HI_REG_V10", "स्मार्टफोन चार्जिंग और बैटरी दोष नीति", "replacement", "Electronics", "All Sellers", "replacement", "स्मार्टफोन या टैबलेट के चार्ज न होने या चालू न होने पर 7 दिनों के भीतर सेवा केंद्र जांच के बाद रिप्लेसमेंट उपलब्ध है।", 2, "smartphone,novaphone,tablet", 7, "days", "delivery", False, None, None),
        ("HI-POL-05", "HI_REG_V10", "जूतों के साइज बदलने और बिना पहने होने की शर्त", "general_return", "Footwear", "All Sellers", "return_refund", "जूते या फुटवियर का साइज छोटा या बड़ा होने पर डिलीवरी के 14 दिनों के भीतर साफ बिना पहने तलों और मूल बॉक्स के साथ साइज बदला जा सकता है।", 3, "shoes,footwear,stridepro", 14, "days", "delivery", False, None, None),
        ("HI-POL-06", "HI_REG_V10", "गलत रंग या गलत सामान डिलीवरी नीति", "replacement", "All", "All Sellers", "replacement", "यदि ऑर्डर किए गए रंग या मॉडल के बजाय गलत सामान प्राप्त हुआ है, तो 7 से 10 दिनों के भीतर मुफ्त पिकअप और सही उत्पाद की डिलीवरी मिलेगी।", 3, None, 7, "days", "delivery", False, None, None),
        ("HI-POL-07", "HI_REG_V10", "मॉनिटर और बॉक्स में गायब एक्सेसरीज़ नियम", "replacement", "Electronics", "All Sellers", "replacement", "यदि मॉनिटर या इलेक्ट्रॉनिक बॉक्स में एचडीएमआई केबल, स्क्रू या चार्जर गायब हैं, तो 10 दिनों के भीतर रिपोर्ट करने पर अलग से पार्ट भेजा जाता है।", 4, "monitor,aeroview", 10, "days", "delivery", False, None, None),
        ("HI-POL-08", "HI_REG_V10", "वॉशिंग मशीन और घरेलू उपकरण 24 माह वारंटी", "warranty", "Home appliances", "All Sellers", "warranty", "रिप्लेसमेंट अवधि समाप्त होने के बाद भी वॉशिंग मशीन मोटर, ड्रम और पीसीबी के लिए 24 महीने की निर्माता ऑनसाइट वारंटी लागू रहती है।", 4, "washing machine,suryawash", 24, "months", "delivery_or_purchase", False, None, None),
        ("HI-POL-09", "HI_REG_V10", "ऑफिस चेयर हाइड्रोलिक और फ्रेम वारंटी", "warranty", "Furniture", "All Sellers", "warranty", "एर्गोनोमिक ऑफिस चेयर के गैस लिफ्ट सिलेंडर और धातु फ्रेम के लिए 24 महीने की वारंटी दी जाती है।", 5, "chair,ergospine", 24, "months", "delivery_or_purchase", False, None, None),
        ("HI-POL-10", "HI_REG_V10", "एयर प्यूरीफायर हेपा फिल्टर उपभोज्य अपवाद", "exception", "Home appliances", "All Sellers", "warranty", "एयर प्यूरीफायर के बदलने योग्य हेपा (HEPA) और कार्बन फिल्टर उपभोज्य भाग हैं और मुफ्त वारंटी से बाहर हैं।", 5, "purifier,vayupure", None, None, None, True, None, None),
        ("HI-POL-11", "HI_REG_V10", "कपड़ों के टैग और बिना धुले वापसी शर्त", "condition", "Clothing", "All Sellers", "return_refund", "शर्ट, जींस या कुर्ता सेट वापस करने के लिए कपड़े बिना धुले और मूल मूल्य टैग लगे होने आवश्यक हैं।", 6, "shirt,kurta,jeans,clothing", None, None, None, False, None, None),
        ("HI-POL-12", "HI_REG_V10", "रिटर्न और वारंटी दावा आवश्यक दस्तावेज़", "documentation", "All", "All Sellers", "warranty", "सभी रिप्लेसमेंट और वारंटी दावों के लिए मूल टैक्स चालान (इनवॉइस), ऑर्डर नंबर और उत्पाद का सीरियल नंबर रखना अनिवार्य है।", 6, None, None, None, None, False, None, None),
        # Regional Telugu policy clauses (12)
        ("TE-POL-01", "TE_REG_V10", "వైర్‌లెస్ ఇయర్‌బడ్స్ సాంకేతిక లోపం రీప్లేస్‌మెంట్ నియమం", "replacement", "Electronics", "All Sellers", "replacement", "వైర్‌లెస్ ఇయర్‌బడ్స్‌లో ఒక వైపు సౌండ్ రాకపోవడం లేదా ఛార్జింగ్ పనిచేయకపోవడం వంటి తయారీ లోపాలు ఉంటే డెలివరీ నుండి 7 రోజుల్లోపు ఉచిత రీప్లేస్‌మెంట్ పొందవచ్చు.", 1, "earbud,echobuds,audio", 7, "days", "delivery", False, None, None),
        ("TE-POL-02", "TE_REG_V10", "తెరిచిన ఇయర్‌బడ్స్ అభిరుచి మినహాయింపు", "exception", "Electronics", "All Sellers", "return_refund", "పరిశుభ్రత కారణాల వల్ల ప్యాకేజింగ్ తెరిచిన ఇన్-ఇయర్ ఇయర్‌బడ్స్‌ను కేవలం సౌండ్ నాణ్యత నచ్చలేదనే కారణంతో వాపసు చేయలేరు.", 1, "earbud,echobuds,earphone", None, None, None, True, None, None),
        ("TE-POL-03", "TE_REG_V10", "భౌతిక మరియు నీటి నష్టం మినహాయింపు", "exception", "Electronics", "All Sellers", "warranty", "ఉత్పత్తి కింద పడిపోవడం, స్క్రీన్ పగలడం లేదా నీరు/ద్రవం వెళ్లడం వల్ల కలిగిన ప్రమాదవశాత్తు నష్టానికి ఉచిత రీప్లేస్‌మెంట్ లేదా సాధారణ వారంటీ వర్తించదు.", 2, "all", None, None, None, True, None, None),
        ("TE-POL-04", "TE_REG_V10", "స్మార్ట్‌ఫోన్ ఛార్జింగ్ మరియు బ్యాటరీ లోపం పాలసీ", "replacement", "Electronics", "All Sellers", "replacement", "స్మార్ట్‌ఫోన్ ఛార్జ్ అవ్వకపోయినా లేదా ఆన్ అవ్వకపోయినా డెలివరీ నుండి 7 రోజుల్లోపు సర్వీస్ సెంటర్ నిర్ధారణతో రీప్లేస్‌మెంట్ లభిస్తుంది.", 2, "smartphone,novaphone,tablet", 7, "days", "delivery", False, None, None),
        ("TE-POL-05", "TE_REG_V10", "బూట్లు సైజు మార్పిడి మరియు వాడని స్థితి షరతు", "general_return", "Footwear", "All Sellers", "return_refund", "షూస్ సైజు సరిపోకపోతే డెలివరీ నుండి 14 రోజుల్లోపు బయట వాడని శుభ్రమైన సోల్స్ మరియు అసలు షూ బాక్స్‌తో సైజు మార్చుకోవచ్చు.", 3, "shoes,footwear,stridepro", 14, "days", "delivery", False, None, None),
        ("TE-POL-06", "TE_REG_V10", "తప్పు రంగు లేదా తప్పు వస్తువు డెలివరీ పాలసీ", "replacement", "All", "All Sellers", "replacement", "మీరు ఆర్డర్ చేసిన రంగు లేదా మోడల్ కాకుండా వేరే వస్తువు వస్తే 7 నుండి 10 రోజుల్లోపు ఉచిత పికప్ మరియు సరైన వస్తువు రీప్లేస్‌మెంట్ అందుతుంది.", 3, None, 7, "days", "delivery", False, None, None),
        ("TE-POL-07", "TE_REG_V10", "మానిటర్ బాక్స్‌లో లేని కేబుల్స్ పంపిణీ నిబంధన", "replacement", "Electronics", "All Sellers", "replacement", "మానిటర్ బాక్స్‌లో హెచ్‌డిఎంఐ కేబుల్ లేదా స్టాండ్ స్క్రూలు లేకపోతే 10 రోజుల్లోపు నివేదించినప్పుడు విడిభాగాలు పంపబడతాయి.", 4, "monitor,aeroview", 10, "days", "delivery", False, None, None),
        ("TE-POL-08", "TE_REG_V10", "వాషింగ్ మెషిన్ 24 నెలల తయారీదారు వారంటీ", "warranty", "Home appliances", "All Sellers", "warranty", "విక్రేత రీప్లేస్‌మెంట్ గడువు ముగిసినప్పటికీ, వాషింగ్ మెషిన్ మోటార్, డ్రమ్ మరియు పిసిబి లోపాలకు 24 నెలల ఆన్‌సైట్ తయారీదారు వారంటీ వర్తిస్తుంది.", 4, "washing machine,suryawash", 24, "months", "delivery_or_purchase", False, None, None),
        ("TE-POL-09", "TE_REG_V10", "ఆఫీస్ కుర్చీ హైడ్రాలిక్ మరియు ఫ్రేమ్ వారంటీ", "warranty", "Furniture", "All Sellers", "warranty", "ఎర్గోస్పైన్ ఆఫీస్ చైర్ హైడ్రాలిక్ గ్యాస్ లిఫ్ట్ మరియు ఫ్రేమ్ నిర్మాణ లోపాలకు 24 నెలల వారంటీ ఉంటుంది.", 5, "chair,ergospine", 24, "months", "delivery_or_purchase", False, None, None),
        ("TE-POL-10", "TE_REG_V10", "ఎయిర్ ప్యూరిఫయర్ హెపా ఫిల్టర్ మినహాయింపు", "exception", "Home appliances", "All Sellers", "warranty", "ఎయిర్ ప్యూరిఫయర్‌లో మార్చుకునే హెపా (HEPA) మరియు కార్బన్ ఫిల్టర్లు వినియోగ వస్తువులు కాబట్టి ఉచిత వారంటీ కిందకు రావు.", 5, "purifier,vayupure", None, None, None, True, None, None),
        ("TE-POL-11", "TE_REG_V10", "దుస్తుల ట్యాగ్‌లు మరియు ఉతకని వాపసు నిబంధన", "condition", "Clothing", "All Sellers", "return_refund", "చొక్కాలు, జీన్స్ లేదా కుర్తా సెట్ వాపసు చేయడానికి అవి ఉతకకుండా మరియు అసలు ధర ట్యాగ్‌లతో ఉండాలి.", 6, "shirt,kurta,jeans,clothing", None, None, None, False, None, None),
        ("TE-POL-12", "TE_REG_V10", "రిటర్న్ మరియు వారంటీ క్లెయిమ్ డాక్యుమెంటేషన్", "documentation", "All", "All Sellers", "warranty", "ప్రతి రీప్లేస్‌మెంట్ లేదా వారంటీ క్లెయిమ్ కోసం అసలు పన్ను ఇన్‌వాయిస్, ఆర్డర్ నంబర్ మరియు సీరియల్ నంబర్ తప్పనిసరిగా ఉంచాలి.", 6, None, None, None, None, False, None, None),
    ]
    for item in extra_clauses:
        add(*item)

    return clauses


ISSUE_EXEMPLARS_SEED = [
    # functional_defect (EN, TE, HI, code-mixed)
    ("functional_defect", "en", "Left side of my earbuds has no sound and stopped working", "replacement"),
    ("functional_defect", "en", "My phone is not charging when plugged in", "replacement"),
    ("functional_defect", "en", "Washing machine stopped working and drum is not spinning after three months", "warranty"),
    ("functional_defect", "te", "నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు", "replacement"),
    ("functional_defect", "te", "నా ఫోన్ ఛార్జ్ అవ్వడం లేదు", "replacement"),
    ("functional_defect", "te", "వాషింగ్ మెషిన్ పనిచేయడం ఆగిపోయింది", "warranty"),
    ("functional_defect", "hi", "मेरे ईयरबड्स की बाईं तरफ़ से आवाज़ नहीं आ रही है", "replacement"),
    ("functional_defect", "hi", "मेरा फोन चार्ज नहीं हो रहा है", "replacement"),
    ("functional_defect", "hi", "तीन महीने बाद मेरी वॉशिंग मशीन काम करना बंद कर दी है", "warranty"),
    ("functional_defect", "mixed", "Mera earbuds left side sound nahi aa raha hai", "replacement"),
    ("functional_defect", "mixed", "Naa earbuds charging avvatam ledu working ledu", "replacement"),

    # preference_dissatisfaction
    ("preference_dissatisfaction", "en", "I opened my earbuds but I do not like the sound quality", "return_refund"),
    ("preference_dissatisfaction", "en", "Opened the box and changed my mind about the audio bass", "return_refund"),
    ("preference_dissatisfaction", "te", "నేను ఇయర్‌బడ్స్ ప్యాక్ తెరిచాను కానీ సౌండ్ క్వాలిటీ నచ్చలేదు", "return_refund"),
    ("preference_dissatisfaction", "hi", "मैंने ईयरबड्स खोले हैं लेकिन मुझे साउंड क्वालिटी पसंद नहीं आई", "return_refund"),
    ("preference_dissatisfaction", "mixed", "Earbuds open chesanu kani sound quality nachaledu", "return_refund"),

    # size_mismatch
    ("size_mismatch", "en", "My running shoes do not fit properly, size is too tight", "return_refund"),
    ("size_mismatch", "te", "నా షూస్ సైజు సరిపోవడం లేదు", "return_refund"),
    ("size_mismatch", "hi", "मेरे जूतों का साइज फिट नहीं आ रहा है", "return_refund"),
    ("size_mismatch", "mixed", "Shoes size tight hai exchange karna hai", "return_refund"),

    # wrong_item
    ("wrong_item", "en", "I received a different colour from what I ordered", "replacement"),
    ("wrong_item", "en", "Seller delivered the wrong item instead of my order", "replacement"),
    ("wrong_item", "te", "నేను ఆర్డర్ చేసినదానికి బదులుగా వేరే రంగు వస్తువు వచ్చింది", "replacement"),
    ("wrong_item", "hi", "मुझे गलत सामान मिला है जो मैंने ऑर्डर नहीं किया था", "replacement"),
    ("wrong_item", "mixed", "Wrong colour item deliver aindi", "replacement"),

    # missing_accessories
    ("missing_accessories", "en", "HDMI cable and stand screws are missing from the monitor box", "replacement"),
    ("missing_accessories", "te", "బాక్స్‌లో కేబుల్ మరియు యాక్సెసరీలు రాలేదు", "replacement"),
    ("missing_accessories", "hi", "बॉक्स में केबल और एक्सेसरीज़ गायब हैं", "replacement"),

    # accidental_damage
    ("accidental_damage", "en", "I accidentally dropped my tablet and cracked the screen with water spill", "alternative_support"),
    ("accidental_damage", "te", "నా ట్యాబ్లెట్ కింద పడిపోయి స్క్రీన్ పగిలింది నీరు పడింది", "alternative_support"),
    ("accidental_damage", "hi", "मेरा टैबलेट गलती से गिर गया और स्क्रीन टूट गई पानी भी गिरा", "alternative_support"),
]
