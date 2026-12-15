# B1 passage store: verbatim text copied from pages opened in Chrome on 2026-10-15 (get_page_text / pdf.js).
# Used by B1_build_excerpts.py to write work/sources/B1-###.txt. Keys -> (url, label, text)
U_S = "https://www.govinfo.gov/content/pkg/BILLS-119s4281is/xml/BILLS-119s4281is.xml"
U_N = "https://www.govinfo.gov/content/pkg/CREC-2026-07-14/html/CREC-2026-07-14-pt1-PgS3947.htm"
U_A = "https://docs.house.gov/meetings/FA/FA00/20260422/119191/BILLS-1198170ANSih-U1.pdf"
U_A1 = "https://docs.house.gov/meetings/FA/FA00/20260422/119191/BILLS-119-8170-B001322-Amdt-1.pdf"
U_H = "https://www.govinfo.gov/content/pkg/BILLS-119hr8170ih/xml/BILLS-119hr8170ih.xml"
U_E = "https://www.ecfr.gov/api/versioner/v1/full/2026-01-01/title-15.xml?part=774"
U_E734 = "https://www.ecfr.gov/api/versioner/v1/full/2026-01-01/title-15.xml?part=734&section=734.4"
U_P = "https://www.govinfo.gov/content/pkg/PLAW-117publ263/html/PLAW-117publ263.htm"

P = {}
def add(k, url, label, text): P[k] = (url, label, text.strip())

# ---------------- S. 4281 ----------------
add("S_c1", U_S, "S. 4281 sec. 3(c)(1)", """(c) Application Of Controls And Exhaustion Of Diplomatic Recourse.—
(1) APPLICATION OF CONTROLS.—Not later than 150 days after the date of the enactment of this Act, and annually thereafter, the Secretary of Commerce, in consultation with the Secretary of State, shall issue regulations that—
(A) apply countrywide controls to covered semiconductor manufacturing equipment produced in the United States; and
(B) apply comprehensive end-user or end-use restrictions to all covered facilities located in countries of concern.""")
add("S_c2", U_S, "S. 4281 sec. 3(c)(2)", """(2) EXHAUSTION OF DIPLOMATIC RECOURSE.—Except as provided in paragraph (4), for each allied supplier country, the covered agency heads shall jointly certify, not later than 150 days after the date of the enactment of this Act, to the appropriate congressional committees that either—
(A) the country has implemented—
(i) countrywide controls, or policies that have the same practical effect, on all semiconductor manufacturing equipment that is subject to the jurisdiction of the allied supplier country; and
(ii) licensing requirements, with a policy of denying the license, for the export of all applicable items to any covered facility, or other policies with the same practical effect; or
(B) (i) the country has not adopted the controls described in subparagraph (A) or (B) of subsection (b)(1);
(ii) the covered agency heads have prioritized and exhausted available diplomatic channels;
(iii) such channels have failed to secure export controls from the allied supplier country that have the same practical effect as those described in subparagraphs (A) and (B) of subsection (b)(1); and
(iv) continued delay would materially undermine the national security of the United States.""")
add("S_c3", U_S, "S. 4281 sec. 3(c)(3)", """(3) EXTENSION OF CONTROLS.—For each allied supplier country for which the covered agency heads submitted a certification described in paragraph (2)(B), the Secretary of Commerce, in consultation with the Secretary of State, shall issue regulations that—
(A) establish jurisdiction over and apply countrywide controls, by directly controlling the equipment, indirectly restricting the end-use of essential components of such equipment, or both, to covered semiconductor manufacturing equipment exported from the allied supplier country;
(B) require a license for the servicing of any applicable item that is also subject to the jurisdiction of the allied supplier country in any covered facility located in a country of concern and implement a policy of denying the license for such servicing; and
(C) establish jurisdiction over applicable items from the allied supplier country and apply end-user or end-use controls prohibiting the export of such items to any covered facility.""")
add("S_g2_3", U_S, "S. 4281 sec. 3(g)(2)-(3)", """(g) Definitions.—In this section:
(2) ALLIED SUPPLIER COUNTRY.—The term “allied supplier country” means any country that—
(A) is not a country of concern; and
(B) is engaged in the production of covered semiconductor manufacturing equipment.
(3) APPLICABLE ITEM.—The term “applicable item” means any item that is or can be made subject to the Export Administration Regulations, including—
(A) a United States-origin item;
(B) a foreign-produced item that is the direct product of, or produced by plants or major components that are the direct product of, United States-origin software or technology subject to the Export Administration Regulations;
(C) a foreign-produced item with more than zero percent de minimis United States-origin content; and
(D) a foreign-produced item that contain United States-origin or foreign-produced integrated circuits that are presumptively designed or produced, directly or indirectly, with technology, software, or equipment that is subject to the Export Administration Regulations.""")
add("S_g5", U_S, "S. 4281 sec. 3(g)(5)", """(5) CAPABILITIES COMPARABLE TO THOSE OF THE PRODUCT SOLD BY THE GLOBAL MARKET LEADER.—The term “capabilities comparable to those of the product sold by the global market leader” means, considering cost, throughput, reliability, precision, and any other relevant factors, advanced-node integrated circuit makers headquartered outside of countries of concern, when selecting a tool for use in high-volume manufacturing, would be indifferent about using, or would prefer to use, the tool produced by the country of concern, rather than a tool sold by the company with the greatest share of the global market for tools used to accomplish the same function.""")
add("S_g7", U_S, "S. 4281 sec. 3(g)(7)", """(7) COUNTRYWIDE CONTROLS.—The term “countrywide controls” means licensing requirements, with a policy of denying any such license, for the export, reexport, in-country transfer, or servicing of specified items to any destination within a country of concern, excluding exports where the destination is a fabrication facility that existed as of the date of the enactment of this Act and remains owned and operated by a company headquartered, and the ultimate parent company of which is headquartered, outside of any country of concern.""")
add("S_g9", U_S, "S. 4281 sec. 3(g)(9)", """(9) COVERED FACILITY.—The term “covered facility” means—
(A) a facility engaged in the production of advanced-node integrated circuits which is owned or operated by an entity headquartered in, or whose ultimate parent company is headquartered in, a country of concern; or
(B) any facility owned or operated by, or in common ownership or control with—
(i) any entity referenced in subparagraphs (A) or (B) of section 5949(j)(3) of the James M. Inhofe National Defense Authorization Act for Fiscal Year 2023 (Public Law 117–263; 41 U.S.C. 4713 note);
(ii) Hua Hong Semiconductor Limited;
(iii) Huawei Technologies Company;
(iv) any producer, manufacturer, or developer of semiconductor manufacturing equipment that is headquartered in, or the ultimate parent company of which is headquartered in, a country of concern; or
(v) any entity that is a subsidiary, affiliate, or successor to, or has a joint venture, teaming agreement, joint development or research agreement, technology transfer or collaboration agreement, or other similar type of arrangement with an entity described in any of clauses (i) through (iv).""")
add("S_g10", U_S, "S. 4281 sec. 3(g)(10)", """(10) COVERED SEMICONDUCTOR MANUFACTURING EQUIPMENT.—The term “covered semiconductor manufacturing equipment”—
(A) means semiconductor manufacturing equipment or a component therefor that—
(i) is an applicable item; and
(ii) the covered agency heads determine no country of concern produces in sufficient volumes and with capabilities comparable to those of the product sold by the global market leader, as of the date of the enactment of this Act; and
(B) includes, at a minimum—
(i) all semiconductor manufacturing equipment, materials, and software that, as of the date of the enactment of this Act, require a license for the export, reexport, or in-country transfer to any destination in a country of concern;
(ii) all deep ultraviolet immersion photolithography machines, through silicon via deposition and etch tools, cryogenic etch equipment, and cobalt deposition equipment; and
(iii) all semiconductor manufacturing equipment or components specified in Export Control Classification Number 3B993 (as in effect on the date of the enactment of this Act) except any item the covered agency heads determine do not meet the requirements of subparagraph (A).""")
add("S_g12_13", U_S, "S. 4281 sec. 3(g)(12)-(13)", """(12) IN SUFFICIENT VOLUMES.—The term “in sufficient volumes” means in volumes sufficient to meet 75 percent of current demand from all countries of concern.
(13) SERVICING.—The term “servicing” means any servicing of equipment or components, whether in-person or remote, including installation, calibration, repair, overhauling, refurbishing, testing, diagnosing, updating software or firmware, training, field services, application support engineering, customization, technical assistance, process adjustments, troubleshooting, and transfer of industry best practices for maintenance.""")
add("S_defs_list", U_S, "S. 4281 sec. 3(g) list of defined terms (headings as printed)", """[Headings of sec. 3(g), as printed: (1) ADVANCED-NODE INTEGRATED CIRCUITS; (2) ALLIED SUPPLIER COUNTRY; (3) APPLICABLE ITEM; (4) APPROPRIATE CONGRESSIONAL COMMITTEES; (5) CAPABILITIES COMPARABLE TO THOSE OF THE PRODUCT SOLD BY THE GLOBAL MARKET LEADER; (6) COUNTRY OF CONCERN; (7) COUNTRYWIDE CONTROLS; (8) COVERED AGENCY HEADS; (9) COVERED FACILITY; (10) COVERED SEMICONDUCTOR MANUFACTURING EQUIPMENT; (11) EXPORT; IN-COUNTRY TRANSFER; REEXPORT; EXPORT ADMINISTRATION REGULATION; (12) IN SUFFICIENT VOLUMES; (13) SERVICING. No entry defines "specified items" (used in (7)) or "semiconductor manufacturing equipment". Reader's compilation of the printed headings.]""")

# ---------------- SA 6691 sec. 6040 ----------------
add("N_c2", U_N, "SA 6691 sec. 6040(c)(1)-(2)", """(c) Controls on United States Equipment and Extension of Controls.--
(1) Application of controls on united states equipment.-- Not later than 150 days after the date of the enactment of this Act, and annually thereafter, the Under Secretary of Commerce for Industry and Security shall issue regulations that--
(A) update United States countrywide controls to covered semiconductor manufacturing equipment produced in the United States; and
(B) update comprehensive United States end-user or end-use restrictions to all covered facilities located in a country of concern.
(2) Extension of controls to allied supplier countries.--
(A) In general.--Except as provided in subparagraph (B), for any allied supplier country for which a certification is submitted under subsection (b)(3)(B), the Under Secretary of Commerce for Industry and Security shall issue regulations, not later than the date of the submission of such certification, that--
(i) establish United States jurisdiction over covered semiconductor manufacturing equipment and applicable items exported, reexported, or in-country transferred from, or produced in, such country; and
(ii) apply--
(I) countrywide controls to all covered semiconductor manufacturing equipment produced in such country;
(II) a license requirement, subject to a presumption of denial, for the servicing of any applicable item located in a covered facility; and
(III) end-user and end-use controls prohibiting the export, reexport, or in-country transfer of an applicable item to any covered facility.""")
add("N_i3", U_N, "SA 6691 sec. 6040(i)(2)-(3)", """(i) Definitions.--In this section:
(2) The term ``allied supplier country'' means any country that--
(A) is not a country of concern; and
(B) is engaged in the production of covered semiconductor manufacturing equipment.
(3) The term ``applicable item'' means any item that is or can be made subject to the Export Administration Regulations, including--
(A) a United States-origin item;
(B) a foreign-produced item that is the direct product of, or produced by plants or major components that are the direct product of, United States-origin software or technology subject to the Export Administration Regulations;
(C) a foreign-produced item with more than zero percent de minimis United States-origin content; and
(D) a foreign-produced item that contains United States-origin or foreign-produced integrated circuits that are presumptively designed or produced, directly or indirectly, with technology, software, or equipment that is subject to the Export Administration Regulations.""")
add("N_i7", U_N, "SA 6691 sec. 6040(i)(7)", """(7) The term ``countrywide controls'' means, with respect to semiconductor manufacturing equipment, a licensing requirements, with a policy of presumption of denial, for the export, reexport, or in-country transfer of the item to or in a country of concern, and a licensing requirement, with a policy of presumption of denial, for the servicing of the item located in a country of concern, excluding exports, reexports, in-country transfers or servicing where the destination is a fabrication facility that existed as of the date of the enactment of this Act and remains owned and operated by a company headquartered, and the ultimate parent company of which is headquartered, outside of any country of concern.""")
add("N_i8", U_N, "SA 6691 sec. 6040(i)(8)", """(8) The term ``covered facility'' means--
(A) a facility engaged in the production of advanced-node integrated circuits which is owned or operated by an entity headquartered in, or whose ultimate parent company is headquartered in, a country of concern; or
(B) any facility owned or operated by, or in common ownership or control with--
(i) Semiconductor Manufacturing International Corporation;
(ii) Hua Hong Semiconductor Limited;
(iii) Huawei Technologies Company;
(iv) ChangXin Memory Technologies;
(v) Yangtze Memory Technologies Corporation;
(vi) any producer, manufacturer, or developer of semiconductor manufacturing equipment that is headquartered in, or the ultimate parent company of which is headquartered in, a country of concern; or
(vii) any entity that is a subsidiary or affiliate of or a successor to any entity described in clauses (i) through (vi).""")
add("N_i9", U_N, "SA 6691 sec. 6040(i)(9)", """(9) The term ``covered semiconductor manufacturing equipment''--
(A) means semiconductor manufacturing equipment or a component therefor that--
(i) is an applicable item; and
(ii) the Under Secretary of Commerce for Industry and Security and the Secretary of State jointly determine that no country of concern produces in sufficient volumes and with capabilities comparable to those of the product sold by the global market leader, as of the date of the enactment of this Act; and
(B) includes, at a minimum--
(i) all deep ultraviolet immersion photolithography machines, through silicon via deposition and etch tools, cryogenic etch equipment, and cobalt deposition equipment; and
(ii) all semiconductor manufacturing equipment or components specified in Export Control Classification Number 3B001 or 3B002, or equipment meeting the parameters of Export Control Classification Number 3B993.f.1 (excluding the parameters described in 3B993.F.1.b2), as in effect on January 1, 2026, except any item the Under Secretary of Commerce for Industry and Security and the Secretary of State jointly determine does not meet the requirements of subparagraph (A).""")
add("N_i11_12", U_N, "SA 6691 sec. 6040(i)(5), (11)-(12)", """(5) The term ``capabilities comparable to those of the product sold by the global market leader'' means, considering cost, throughput, reliability, precision, and any other relevant factors, advanced-node integrated circuit makers headquartered outside of countries of concern, when selecting a tool for use in high-volume manufacturing, would be indifferent about using, or would prefer to use, the tool produced by the country of concern, rather than a tool sold by the company with the greatest share of the global market for tools used to accomplish the same function.
(11) The term ``in sufficient volumes'' means in volumes sufficient to meet 75 percent of current demand from all countries of concern.
(12) The term ``servicing'' means any servicing of equipment or components, whether in-person or remote, including installation, calibration, repair, overhauling, refurbishing, testing, diagnosing, updating software or firmware, training, field services, application support engineering, customization, technical assistance, process adjustments, troubleshooting, and transfer of industry best practices for maintenance.""")
add("N_defs_note", U_N, "SA 6691 sec. 6040(i) defined terms", """[Reader's note: sec. 6040(i) defines terms (1) advanced-node integrated circuits, (2) allied supplier country, (3) applicable item, (4) appropriate congressional committees, (5) capabilities comparable..., (6) country of concern, (7) countrywide controls, (8) covered facility, (9) covered semiconductor manufacturing equipment, (10) export etc., (11) in sufficient volumes, (12) servicing. No definition of "semiconductor manufacturing equipment" appears; the text of (i)(7) says "with respect to semiconductor manufacturing equipment" and has no "specified items" term.]""")

# ---------------- House substitute (ANS) and Amendment no. 1 ----------------
add("A_f3", U_A, "House ANS to H.R. 8170, sec. 3(f)(2)-(3)", """(2) EXHAUSTION OF DIPLOMATIC RECOURSE.— By not later than the date that is 240 days after the date of the enactment of this Act, the covered agency heads shall jointly either—
(A) certify to the appropriate congressional committees that all allied supplier countries have implemented—
(i) countrywide controls over all key chokepoint semiconductor manufacturing equipment subject to the allied supplier country’s jurisdiction, or other controls and licensing policies having the same practical effect; and
(ii) license requirements for all applicable items, with a licensing policy of presumption of denial, or other controls and licensing policies having the same practical effect; or
(B) provide a list to the appropriate congressional committees of any allied supplier countries that have not implemented all controls described in subparagraph (A)(i) or (ii).
(3) EXTENSION OF CONTROLS.—Unless the covered agency heads provide the certification in paragraph (2)(A), the Secretary shall impose United States controls on or establish United States jurisdiction over and issue regulations that, directly or indirectly, such as by restricting the end-uses of essential components of such equipment that are already subject to United States jurisdiction, clarifying applications of section 764.2 or General Prohibition 10 of section 736.2 of the Export Administration Regulations, or other methods—
(A) apply countrywide controls to all key chokepoint semiconductor manufacturing equipment exported or re-exported from countries identified by the covered agency heads under paragraph (2)(B) and countries of concern, whether by establishing jurisdiction over such items and applying controls directly, or indirectly, such as by restricting the end-uses of essential components of such equipment that are already subject to United States jurisdiction, removing existing license exemptions for key chokepoint semiconductor manufacturing equipment and components for allied supplier countries in the Export Administration Regulations, clarifying the application of section 764.2 or General Prohibition 10 of section 736.2 of the Export Administration Regulations, or other methods;
(B) require a license for all servicing of any applicable item located in any key semiconductor manufacturing facility, including by clarifying the application of section 764.2 or General Prohibition 10 of section 736.2 of the Export Administration Regulations; and
(C) establish jurisdiction over, and apply end-user or end-use controls prohibiting, the export or re-export from countries identified by the covered agency heads under paragraph (2)(B) and countries of concern of all applicable items to any key semiconductor manufacturing facility.
[Amendment no. 1, page 8 line 14: strike "all applicable items" and insert "the exports, reexports, or transfers for all applicable items to any key semiconductor manufacturing facility" (affects (2)(A)(ii)).]""")
add("A_6_3", U_A, "House ANS to H.R. 8170, sec. 6(2)-(3), (6)", """(2) ALLIED SUPPLIER COUNTRY.—The term “allied supplier country” means any country that—
(A) is not a country of concern; and
(B) is engaged in the production of key chokepoint semiconductor manufacturing equipment.
(3) APPLICABLE ITEM.—The term “applicable item” means any item that is or can be made subject to the Export Administration Regulations, including—
(A) a foreign-produced item that is the direct product of, or produced by plants or major components that are themselves the direct product of software or technology subject to the Export Administration Regulations;
(B) a foreign-produced item with more than zero percent de minimis controlled United States-origin content; and
(C) a foreign-produced item that contain United States-origin or foreign-produced integrated circuits that are presumptively designed or produced, directly or indirectly, with technology, software, or equipment that is subject to the Export Administration Regulations.
(6) COUNTRYWIDE CONTROLS.—The term “countrywide controls” means licensing requirements and a policy of presumption of denial for the export, reexport, or in-country transfer, and licensing requirements for servicing, of all specified items to any destination within any country of concern, excluding exports where the destination is a manufacturing facility that existed as of the date of the enactment of this Act and remains owned and operated by a company headquartered, and having an ultimate parent headquartered, outside of any country of concern.""")
add("A_6_8", U_A, "House ANS to H.R. 8170, sec. 6(8)", """(8) KEY SEMICONDUCTOR MANUFACTURING FACILITY.—The term “key semiconductor manufacturing facility” means any facility—
(A) which is—
(i) located in a country of concern;
(ii) engaged in the production of advanced-node integrated circuits; and
(iii) not a manufacturing facility that—
(I) existed as of the date of the enactment of this Act; and
(II) remains owned and operated by a company which is headquartered and has an ultimate parent headquartered outside of any country of concern; or
(B) of any entity described in section 5949(j)(3)(A) or (B) of the James M. Inhofe National Defense Authorization Act for Fiscal Year 2023 that is restricted by end-user or end-use U.S. controls as of January 1, 2026, including end-user or end-use controls described in the interim final rule, titled “Implementation of Additional Due Diligence Measures for Advanced Computing Integrated Circuits; Amendments and Clarifications; and Extension of Comment Period” (90 Fed. Reg. 5298); or
(C) of any producer or manufacturer of semiconductor manufacturing equipment that is headquartered in, or has an ultimate parent headquartered in, a country of concern.""")
add("A_6_9", U_A, "House ANS to H.R. 8170, sec. 6(9) (as amended by Amendment no. 1)", """(9) KEY CHOKEPOINT SEMICONDUCTOR MANUFACTURING EQUIPMENT.—The term “key chokepoint semiconductor manufacturing equipment”—
(A) means semiconductor manufacturing equipment or a component therefor that—
(i) is an applicable item; and
(ii) the covered agency heads determine no country of concern produces in high volume and with capabilities comparable to those of the product sold by the global market leader; and
(B) includes, at a minimum—
(i) all semiconductor manufacturing equipment, software, subsystems, parts, and components that enable production of or are incorporated into the semiconductor manufacturing equipment that as of the date of the enactment of this Act require a license from the United States or any allied supplier country for export, re-export, or in-country transfer to any destination in a country of concern, with a licensing policy of a presumption of denial;
(ii) all semiconductor manufacturing equipment or components specified in Export Control Classification Number 3B001, 3B002, or equipment meeting the parameters of Export Control Classification Number 3B993.f.1 (excluding the parameters described in 3B993.f.1.b.2), as in effect on January 1, 2026.
[Amendment no. 1, "Page 20, line 18, strike ‘global market leader’ and insert ‘United States and allied supplier countries’." Also "Page 3, line 19, strike ‘the global market leader’ and insert ‘the United States and allied supplier countries’." (sec. 3(b)(1))]""")
add("A_3b", U_A, "House ANS to H.R. 8170, sec. 3(a)-(b)", """(a) IDENTIFYING KEY CHOKEPOINT SEMICONDUCTOR MANUFACTURING EQUIPMENT AND FACILITIES.—Not later than 90 days after the date of the enactment of this Act, and annually thereafter for five years, the covered agency heads shall jointly conduct a review to identify all key chokepoint semiconductor manufacturing equipment and all key semiconductor manufacturing facilities that warrant export controls to safeguard the national security of the United States and its partners and allies.
(b) REVIEW CONTENTS.—The covered agency heads, in carrying out subsection (a), shall, at minimum, assess—
(1) how covered agency heads shall determine if no country of concern produces semiconductor manufacturing equipment in high volume and with capabilities comparable to those of the product sold by the global market leader;
(2) what, if any, semiconductor manufacturing equipment and components therefor meet the criteria outlined in subsection (a) as key chokepoint semiconductor manufacturing equipment, such as electrostatic chucks, deep ultraviolet light sources, and certain radio frequency power generators, impedance matching networks, optics, and lasers;
[Amendment no. 1: page 3 line 19 'the global market leader' replaced by 'the United States and allied supplier countries'; page 3 line 20 inserts 'specific' before 'semiconductor'.]""")
add("A_6_12", U_A, "House ANS to H.R. 8170, sec. 6(12), sec. 4", """(12) SERVICING.—The term “servicing” means any servicing of equipment or components, whether in-person or remote, including installation, calibration, repair, overhauling, refurbishing, testing, diagnosing, updating software or firmware, training, field services, application support engineering, customization, technical assistance, process adjustments, troubleshooting, and transfer of industry best practices for maintenance.
SEC. 4. RULES OF CONSTRUCTION. Nothing in this Act may be construed to direct the covered agency heads to enact unilateral controls or licensing policies in which any allied supplier country’s controls or licensing policies do not have the same practical effect as United States controls.""")

# ---------------- H.R. 8170 as introduced ----------------
add("H_c3", U_H, "H.R. 8170 (IH) sec. 3(c)(2)-(3)", """(2) EXHAUSTION OF DIPLOMATIC RECOURSE.—By the date that is 150 days after the date of the enactment of this Act, the covered agency heads shall jointly either—
(A) certify to the appropriate congressional committees that all allied supplier countries have implemented—
(i) countrywide controls over all covered semiconductor manufacturing equipment subject to the allied supplier country’s jurisdiction, or other controls and licensing policies having the same practical effect; and
(ii) license requirements for all applicable items, with a licensing policy of denial, or other controls and licensing policies having the same practical effect; or
(B) provide a list to the appropriate congressional committees of any allied supplier countries that have not implemented all controls described in subparagraph (A)(i) or (ii).
(3) EXTENSION OF CONTROLS.—Unless the covered agency heads provide the certification in subparagraph (A), the covered agency heads shall issue regulations that—
(A) establish U.S. jurisdiction over and apply countrywide controls to all covered semiconductor manufacturing equipment and components therefor exported from countries identified by the covered agency heads under subsection (c)(2)(B), whether by establishing jurisdiction over such items and applying controls directly, or by restricting the end-uses of essential components of such equipment that are already subject to U.S. jurisdiction, or both;
(B) require a license for all servicing of any applicable item located in any covered facility, and implement a policy of denial for such servicing; and
(C) establish jurisdiction over, and apply end-user or end-use controls prohibiting, the export from countries identified by the covered agency heads under subsection (c)(2)(B) of all applicable items to any covered facility.""")
add("H_i3", U_H, "H.R. 8170 (IH) sec. 3(i)(3), (6)", """(3) APPLICABLE ITEM.—The term “applicable item” means any item that is or can be made subject to the Export Administration Regulations, including—
(A) a foreign-produced item that is the direct product of, or produced by plants or major components that are themselves the direct product of software or technology subject to the Export Administration Regulations;
(B) a foreign-produced item with more than zero percent de minimis controlled United States-origin content; and
(C) a foreign-produced item that contain United States-origin or foreign-produced integrated circuits that are presumptively designed or produced, directly or indirectly, with technology, software, or equipment that is subject to the Export Administration Regulations.
(6) COUNTRYWIDE CONTROLS.—The term “countrywide controls” means licensing requirements and a policy of denial for the export, reexport, transfer or servicing of all specified items to any destination within any country of concern, excluding exports where the destination is a fabrication facility that existed as of the date of the enactment of this Act and remains owned and operated by a company headquartered, and having an ultimate parent headquartered, outside of any country of concern.""")
add("H_i8", U_H, "H.R. 8170 (IH) sec. 3(i)(8)", """(8) COVERED FACILITY.—The term “covered facility” means any facility—
(A) which is—
(i) located in a country of concern;
(ii) engaged in the production of advanced-node integrated circuits; and
(iii) not a fabrication facility that—
(I) existed as of the date of the enactment of this Act; and
(II) remains owned and operated by a company which is headquartered and has an ultimate parent headquartered outside of any country of concern; or
(B) which is or ever has been owned or controlled by, under common ownership or control with, or manufacturing at the direction of—
(i) any entity described in section 5949(j)(3)(A) or (B);
(ii) Huawei or Hua Hong;
(iii) any producer, manufacturer, or developer of semiconductor manufacturing equipment that is headquartered in, or has an ultimate parent headquartered in, a country of concern; or
(iv) any entity that is a subsidiary, affiliate, or successor to, or has a joint venture, teaming agreement, joint development or research agreement, technology transfer or collaboration agreement, or other similar type of arrangement with an entity described in paragraph (10)(B)(i), (ii), or (iii).""")
add("H_i9", U_H, "H.R. 8170 (IH) sec. 3(i)(9)", """(9) COVERED SEMICONDUCTOR MANUFACTURING EQUIPMENT.—The term “covered semiconductor manufacturing equipment”—
(A) means semiconductor manufacturing equipment or a component therefor that—
(i) is an applicable item; and
(ii) the covered agency heads determine no country of concern produces in high volume and with capabilities comparable to those of the product sold by the global market leader, as of the date of the enactment of this Act; and
(B) includes, at a minimum—
(i) all semiconductor manufacturing equipment, materials, and software that at the date of passage of this Act require a license for export, re-export, or in-country transfer to any destination in a country of concern;
(ii) all deep ultraviolet immersion photolithography machines, through silicon via deposition and etch tools, cryogenic etch equipment, and cobalt deposition equipment, regardless of overlay or other performance characteristics; and
(iii) presumptively, all semiconductor manufacturing equipment or components specified in Export Control Classification Number 3B001, 3B002, or 3B993 as of the date of the enactment of this Act, except any items the covered agency heads determine are not covered semiconductor manufacturing equipment.""")
add("H_sc", U_H, "H.R. 8170 (IH) sec. 2(6)", """(6) certain entities, including ChangXin Memory Technologies (CXMT), Hua Hong, Semiconductor Ltd. (Hua Hong), Huawei, Technologies Co. Ltd. (Huawei), Semiconductor Manufacturing International Corporation (SMIC), Yangtze Memory Technologies Corp. (YMTC), Advanced Micro-Fabrication Equipment Inc. China (AMEC), Beijing E-Town Semiconductor Technology Co., Ltd. (E-Town Semiconductor), NAURA Technology Group Co., Ltd. (NAURA), Piotech Semiconductor Equipment Co., Ltd. (Piotech), ACM Research, Inc. (ACM Research), PNC Process Systems Co., Ltd. (PNC Process Systems), Skyverse Technology Co. (Skyverse), Shanghai Micro Electronics Equipment (Group) (SMEE), Kingsemi Co., Ltd. (Kingsemi), and Hwatsing Technology Co. Ltd. (Hwatsing) are engaged in efforts to produce advanced-node integrated circuits and especially crucial for the Military-Civil Fusion efforts of the People’s Republic of China and warrant comprehensive export controls to prevent those companies from accessing items made with United States technologies;""")

# ---------------- Public Law 117-263 sec. 5949 ----------------
add("P_5949", U_P, "Pub. L. 117-263 sec. 5949 (definitions paragraphs (2)-(3); subsection letter inferred as (j) from MATCH cross-references)", """(2) Covered entity.--The term ``covered entity'' means an entity that--
(A) develops, domestically or abroad, a design of a semiconductor that is the direct product of United States origin technology or software; and
(B) purchases covered semiconductor products or services from an entity described in subparagraph (A) or (C) of paragraph (3).
(3) Covered semiconductor product or services.--The term ``covered semiconductor product or services'' means any of the following:
(A) A semiconductor, a semiconductor product, a product that incorporates a semiconductor product, or a service that utilizes such a product, that is designed, produced or provided by, Semiconductor Manufacturing International Corporation (SMIC) (or any subsidiary, affiliate, or successor of such entity).
(B) A semiconductor, a semiconductor product, a product that incorporates a semiconductor product, or a service that utilizes such a product, that is designed, produced, or provided by ChangXin Memory Technologies (CXMT) or Yangtze Memory Technologies Corp (YMTC) (or any subsidiary, affiliate, or successor of such entities).
(C) A semiconductor, semiconductor product, or semiconductor service produced or provided by an entity that the Secretary of Defense or the Secretary of Commerce, in consultation with the Director of the National Intelligence or the Director of the Federal Bureau of Investigation, determines to be an entity owned or controlled by, or otherwise connected to, the government of a foreign country of concern, provided that the determination with respect to such entity is published in the Federal Register.""")

# ---------------- eCFR 15 CFR 774 Supp. 1 (version 2026-01-01) ----------------
add("E_3B001c", U_E, "15 CFR part 774 Supp. 1, ECCN 3B001.c (eCFR version 2026-01-01)", """c. Etch equipment.
c.1. Equipment designed for dry etching as follows:
c.3. Equipment designed for anisotropic dry etching having all of following:
c.3.a Two or more RF independent sources;
c.3.b Two or more independent gas sources;
c.3.c 'Process uniformity tuning' for wafer thickness variation compensation; and
c.3.d Through Silicon Via (TSV) reveal Endpoint Detection (EPD);
c.4. Equipment designed for Through Silicon Via (TSV) etch having all of the following:
c.4.a. Silicon etch rate greater than 7 microns per minute;
c.4.b. Within wafer (WIW) etch depth non-uniformity of less than or equal 2 percent; and
c.4.c. A Through Silicon Via (TSV) aspect ratio greater than or equal to 10:1.
3. For the purposes of 3B001.c.3, 'process uniformity tuning' is the process of compensating for incoming wafer thickness variations after grinding.""")
add("E_3B001d", U_E, "15 CFR part 774 Supp. 1, ECCN 3B001.d (eCFR version 2026-01-01), selected paragraphs", """d. Semiconductor manufacturing deposition equipment, as follows:
d.1. Equipment designed for cobalt (Co) electroplating or cobalt electroless-plating deposition processes;
d.4.d. Equipment designed to fabricate copper (Cu) interconnects by performing all of the following processes:
d.4.d.1. Deposition of a cobalt (Co) or ruthenium (Ru) layer using an organometallic compound and having a process pressure greater than 133.3 Pa and less than 13.33 kPa, while maintaining the wafer substrate at a temperature greater than 20 °C and less than 500 °C; and
d.4.d.2. Deposition of a copper layer using a physical vapor deposition technique and having a process pressure greater than 133.3 mPa and less than 13.33 Pa, while maintaining the wafer substrate at a temperature below 500 °C;
d.6. Atomic Layer Deposition (ALD) equipment designed for area selective deposition of a barrier or liner using an organometallic compound;""")
add("E_3B001ctl", U_E, "15 CFR part 774 Supp. 1, ECCN 3B001 license requirements (eCFR 2026-01-01)", """3B001 Equipment for the manufacturing of semiconductor devices, materials, or related equipment, as follows (see List of Items Controlled) and “specially designed” “components” and “accessories” therefor.
Reason for Control: NS, RS, AT
NS applies to 3B001.c.1.a, 3B001.c.1.c, and 3B001.q Worldwide control. See § 742.4(a)(5) and (b)(10) of the EAR. RS applies to 3B001.c.1.a, 3B001.c.1.c, and 3B001.q Worldwide control. See § 742.6(a)(10) and (b)(11) of the EAR. NS applies to 3B001.a.1 to a.3, b, e, f.2 to f.4, g to j NS Column 2. NS applies to 3B001.a.4, c, d, f.1, f.5, f.6, k to n, p.2, p.4, r To or within Macau or a destination specified in Country Group D:5 of supplement no. 1 to part 740 of the EAR. See § 742.4(a)(4) of the EAR. RS applies to 3B001.a.4, c, d, f.1, f.5, f.6, k to n, p.2, p.4, r To or within Macau or a destination specified in Country Group D:5 of supplement no. 1 to part 740 of the EAR. See § 742.6(a)(6) of the EAR. AT applies to entire entry AT Column 1.""")
add("E_3B991", U_E, "15 CFR part 774 Supp. 1, ECCN 3B991 (eCFR 2026-01-01), heading, control table and selected paragraphs", """3B991 Equipment not controlled by 3B001, 3B993, or 3B994, for the manufacture of electronic “parts,” “components,” and materials, and “specially designed” “parts,” “components,” and “accessories” therefor.
Reason for Control: AT
Control(s): AT applies to entire entry — AT Column 1.
b.1.k. Surface finishing equipment for the processing of semiconductor wafers as follows:
b.1.k.1. “Specially designed” equipment for backside processing of wafers thinner than 100 micrometer and the subsequent separation thereof; or
b.1.k.2. “Specially designed” equipment for achieving a surface roughness of the active surface of a processed wafer with a two-sigma value of 2 micrometer or less, total indicator reading (TIR);
3B991.b.1.k does not control single-side lapping and polishing equipment for wafer surface finishing.
b.3. Equipment for the assembly of integrated circuits, as follows:
b.3.a. “Stored program controlled” die bonders having all of the following characteristics:
b.3.a.1. “Specially designed” for “hybrid integrated circuits”;
b.3.a.2. X-Y stage positioning travel exceeding 37.5 × 37.5 mm; and
b.3.a.3. Placement accuracy in the X-Y plane of finer than ±10 micrometer;
b.3.b. “Stored program controlled” equipment for producing multiple bonds in a single operation (e.g., beam lead bonders, chip carrier bonders, tape bonders);""")
add("E_3B992", U_E, "15 CFR part 774 Supp. 1, ECCN 3B992 (eCFR 2026-01-01), heading and control table", """3B992 Equipment not controlled by 3B002, 3B993, or 3B994, for the inspection or testing of electronic “components” and materials, (see List of Items Controlled) and “specially designed” “parts,” “components” and “accessories” therefor.
Reason for Control: AT
Control(s): AT applies to entire entry — AT Column 1.
b. Equipment “specially designed” for the inspection or testing of semiconductor devices, integrated circuits and “electronic assemblies”, as follows, and systems incorporating or having the characteristics of such equipment:""")
add("E_3B993", U_E, "15 CFR part 774 Supp. 1, ECCN 3B993 (eCFR 2026-01-01), heading, controls and paragraph headings", """3B993 Specified semiconductor manufacturing equipment as follows (see list of items controls), and “specially designed” “components” and “accessories” therefor.
Reason for Control: RS, AT
Control(s): RS applies to entire entry — See § 742.6(a)(11) of the EAR. AT applies to entire entry — AT Column 1.
Related Controls: (1) See ECCNs 3D993 and 3E993 for associated “software” and “technology” controls. (2) For additional controls that apply to this ECCN, see also § 744.11(a)(2)(v) and § 744.23(a)(4) of the EAR.
[Paragraph headings as printed: b. ion implantation (300 mm); c. Etch equipment (c.1 and c.2 high-aspect-ratio dielectric etch, aspect ratio greater than 30:1; c.3 anisotropic dry etch with pulsed RF); d. Semiconductor manufacturing deposition equipment (d.1-d.4: low-k Si/C films, carbon layers, high-k direct-liquid-injection); f. Lithography commodities; o. Annealing equipment designed for 300 mm wafers; p. Removal and cleaning equipment; q. Inspection and metrology equipment (q.1 patterned wafer defect inspection with defects equal to or less than 21 nm; q.2 overlay/focus metrology).]""")
add("E_3B993q", U_E, "15 CFR part 774 Supp. 1, ECCN 3B993.q (eCFR 2026-01-01)", """q. Inspection and metrology equipment as follows:
q.1. Patterned wafer defect metrology or patterned wafer defect inspection equipment, designed or modified to accept wafers greater than or equal to 300 mm in diameter, and having all of the following:
q.1.a. Designed or modified to detect defects having a size equal to or less than 21 nm; and
q.1.b. Having any of the following:
q.1.b.1. A light source with an optical wavelength less than 400 nm;
q.1.b.2. An electron-beam source with a resolution less (better) than or equal to 1.65 nm;
q.1.b.3. A Cold Field Emission (CFE) electron-beam source; or
q.1.b.4. Two or more electron-beam sources.
q.2. Metrology equipment as follows:
q.2.b. Metrology equipment designed to measure focus or overlay after resist development or after etch on product wafers using image-based overlay or diffraction-based measurements techniques, ...""")
add("E_734_4", U_E734, "15 CFR 734.4(a)(8)-(9) (eCFR version 2026-01-01)", """(8) There is no de minimis level related to the SME FDP rule for a commodity meeting the parameters in ECCNs 3B001.a.4, c, d, f.1, f.5, f.6, k to n, p.2, p.4, r, or 3B002.c of the Commerce Control List (CCL) in supplement no. 1 to part 774 of the EAR, when the commodity contains a U.S.-origin integrated circuit specified under Category 3, 4, or 5 of the CCL, and the commodity is destined for Macau or a destination specified in Country Group D:5, unless excluded from the national security license requirement in § 742.4(a)(4) or the regional stability license requirement in § 742.6(a)(6) of the EAR.
(9) For items related to the Footnote 5 FDP rule, there is no de minimis level for an item meeting the parameters in ECCNs specified in Category 3B (except 3B001.a.4, c, d, f.1, f.5, f.6, k to n, p.2, p.4, r, or 3B002.c) of the Commerce Control List (CCL) in supplement no. 1 to part 774 of the EAR, when the commodity contains a U.S.-origin integrated circuit specified under Category 3, 4, or 5 of the CCL, and the commodity is destined for an entity with a Footnote 5 designation in the license requirement column of the Entity List in supplement no. 4 to part 744 of the EAR, or to an end-user “facility” located in Macau or a destination specified in Country Group D:5 when there is “knowledge” that the commodities will be used in the “production” of logic or DRAM “advanced-node integrated circuits.”""")

U_772 = "https://www.ecfr.gov/api/versioner/v1/full/2026-01-01/title-15.xml?part=772&section=772.1"
U_4872 = "https://www.law.cornell.edu/uscode/text/10/4872"
add("E_772", U_772, "15 CFR 772.1, 'Advanced-node integrated circuits' (eCFR version 2026-01-01)", """Advanced-Node Integrated Circuits (Advanced-Node IC). For parts 734 and 744 of the EAR, “advanced-node integrated circuits” include integrated circuits that meet any of the following criteria:
(1) Logic integrated circuits using a non-planar transistor architecture or with a “production” 'technology node' of 16/14 nanometers or less;
(2) NOT AND (NAND) memory integrated circuits with 128 layers or more; or
(3) Dynamic random-access memory (DRAM) integrated circuits having:
(i) A memory cell area of less than 0.0026 µm 2;
(ii) A memory density greater than 0.20 gigabits per square millimeter; or
(iii) More than 3000 through-silicon vias per die.
[...] For the purposes of paragraph (3) of this definition, the term memory density refers to the capacity of the monolithic die, package, or stack comprising the DRAM integrated circuit measured in gigabits divided by the relevant area. For a monolithic die, the relevant area is the area of the die. For package or stack, the relevant area is the footprint of the package or stack measured in square millimeters. In the case where a stack is contained in a package, use the area of the package.""")
add("P_4872", U_4872, "10 U.S.C. 4872(f)(2) 'covered nation' (the term S. 4281 and SA 6691 use for 'country of concern')", """“covered nation” means—
(A) the Democratic People’s Republic of North Korea;
(B) the People’s Republic of China;
(C) the Russian Federation; and
(D) the Islamic Republic of Iran.""")
add("A_6_5", U_A, "House ANS to H.R. 8170, sec. 6(5)(A) 'country of concern'", """(5) COUNTRY OF CONCERN.—The term “country of concern” means—
(A) the People’s Republic of China, including the Hong Kong and Macau Special Administrative Regions;""")
add("A_amd1", U_A1, "Amendment no. 1 to the ANS (stamp 21 Apr 2026), selected instructions", """Page 3, line 19, strike ‘‘the global market leader’’ and insert ‘‘the United States and allied supplier countries’’.
Page 8, beginning line 14, strike ‘‘all applicable items’’ and insert ‘‘the exports, reexports, or transfers for all applicable items to any key semiconductor manufacturing facility’’.
Page 10, beginning line 19, strike ‘‘Secretary,’’ and all that follows through line 21 and insert ‘‘Secretary—’’.
Page 20, line 18, strike ‘‘global market leader’’ and insert ‘‘United States and allied supplier countries’’.""")
add("R_micron", "https://idahobusinessreview.com/2026/04/22/micron-urges-congress-tighten-chip-tool-export-rules-china/", "Reuters (Karen Freifeld) via Idaho Business Review, 22 Apr 2026 (short quote plus paraphrase)", """[Paraphrase] Article says the bill targets facilities run by CXMT, YMTC and SMIC and critical technology countrywide, that CXMT's advanced facilities already face US export curbs, and that foreign firms such as ASML would need a licence to service equipment at covered facilities.
[Quote, 11 words] "require a license for ASML and other foreign companies to service equipment" """)
