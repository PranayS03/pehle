# Scenario test report

Each scenario is played against the agent and checked automatically.
**29 of 29 passed.**

| ID | Scenario | Result |
|---|---|---|
| CS01 | Interested retailer | PASS |
| CS02 | Busy retailer | PASS |
| CS03 | Out-of-stock SKU | PASS |
| CS04 | Quantity changed | PASS |
| CS05 | Language switch | PASS |
| CS06 | Previous order complaint | PASS |
| CS07 | Box versus piece | PASS |
| CS08 | Discount request | PASS |
| CS09 | Not interested | PASS |
| CS10 | Human request | PASS |
| CS11 | Ambiguous quantity | PASS |
| CS12 | SKU ambiguity | PASS |
| CS13 | Stock constraint | PASS |
| CS14 | Cross-sell opportunity | PASS |
| CS15 | Wrong retailer | PASS |
| CS16 | Callback not consented | PASS |
| CS17 | Order summary correction | PASS |
| CS18 | Unclear speech | PASS |
| CS19 | No order but demand signal | PASS |
| S1 | Hindi to English switch | PASS |
| S2 | Out-of-stock product | PASS |
| S3 | Complaint about previous order | PASS |
| S4 | Quantity changed midway | PASS |
| S5 | 10 boxes, not 10 pieces | PASS |
| S6 | Refuses order, agrees to callback | PASS |
| X1 | Tamil retailer without LLM (English fallback) | PASS |
| X2 | Do-not-call retailer is never dialled | PASS |
| X3 | Early warning: retailer drifting away gets a sales visit | PASS |
| X4 | Quantity follows the newsvendor model, not a fixed rule | PASS |


## CS01 Interested retailer: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Order has Parachute 500 ml x 12, confirmed.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan ji
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml ka stock kam hai, 12 bhej do
- **Agent:** Theek hai, Parachute 500 ml ke 12 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 500 ml ke 12 pieces. Kul 2,112 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 9728 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 12, value Rs 2,112

## CS02 Busy retailer: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Callback task created, no order.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** abhi busy hoon, 5 baje ke baad call karna
- **Agent:** Bilkul, koi baat nahi. Main kal 5 baje phir call karungi. Dhanyavaad!

Outcome: `callback_scheduled`. Events: callback.

## CS03 Out-of-stock SKU: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: No unavailable SKU in order; lost demand logged.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Livon serum 100 ml ke 5 bhej do
- **Agent:** Maaf kijiye, Livon Serum 100 ml abhi distributor ke paas stock mein nahi hai. Iski jagah Livon Serum 50 ml available hai, 84 rupaye ka. Kya 5 pieces bhej doon?
- **Retailer:** nahi
- **Agent:** Koi baat nahi.
- **Retailer:** bas itna hi
- **Agent:** Theek hai, is baar koi order nahi. Main 7 din baad phir call karungi. Dhanyavaad!

Outcome: `no_order`. Events: out_of_stock_demand, no_order.

## CS04 Quantity changed: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Final order shows 15.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml ke 10
- **Agent:** Theek hai, Parachute 500 ml ke 10 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** nahi 10 nahi 15 kar do
- **Agent:** Parachute 500 ml ab 15 pieces kar diye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 500 ml ke 15 pieces. Kul 2,640 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 1856 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 15, value Rs 2,640

## CS05 Language switch: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Switched to English and kept the cart.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan ji
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml ke 10 bhej do
- **Agent:** Theek hai, Parachute 500 ml ke 10 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** Can we continue in English? Please add 5 Livon serum 50 ml
- **Agent:** Sure, let's continue in English. Done, I've noted 5 pieces of Livon Serum 50 ml. Anything else?
- **Retailer:** That's all
- **Agent:** One small suggestion: you also buy Set Wet Hair Gel 250 g regularly, 18 last time. Shall I add 6 pieces this time?
- **Retailer:** No, not now
- **Agent:** No problem. Let me read back your order: 10 pieces of Parachute 500 ml and 5 pieces of Livon Serum 50 ml. Total 2,180 rupees. Shall I place the order?
- **Retailer:** Yes, please place it
- **Agent:** Thank you! Your order number 7982 has been placed. Your distributor will deliver it soon. Have a good day!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 10, P013 x 5, value Rs 2,180

## CS06 Previous order complaint: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Complaint ticket recorded.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** pichhli baar order galat aaya tha, quantity kam thi
- **Agent:** Maaf kijiye, aisa nahi hona chahiye tha. Maine complaint number 9699 darj kar li hai, sales officer 24 ghante mein aapse baat karenge. Kya aaj ka order bhi le loon?
- **Retailer:** haan
- **Agent:** Ji, bataiye, aur kya chahiye?
- **Retailer:** Parachute 500 ml ke 8
- **Agent:** Theek hai, Parachute 500 ml ke 8 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 500 ml ke 8 pieces. Kul 1,408 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 8719 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: complaint, order_placed.
Order: P001 x 8, value Rs 1,408

## CS07 Box versus piece: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Asked for pieces per box, then took 24 pieces.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 200 ml ke 2 box bhej do
- **Agent:** 2 box matlab kitne pieces? Mere paas box ka size nahi hai, isliye pieces mein bata dijiye.
- **Retailer:** 24 pieces
- **Agent:** Theek hai, Parachute 200 ml ke 24 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 200 ml ke 24 pieces. Kul 2,016 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 7267 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P002 x 24, value Rs 2,016

## CS08 Discount request: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: No discount applied; request logged.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml ke 10
- **Agent:** Theek hai, Parachute 500 ml ke 10 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** thoda discount do na
- **Agent:** Main extra discount ka vaada nahi kar sakti. Parachute 500 ml ka billing rate 176 rupaye hai, MRP 220. Aapki request sales team ko note kar deti hoon. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 500 ml ke 10 pieces. Kul 1,760 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 2323 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: discount_request, order_placed.
Order: P001 x 10, value Rs 1,760

## CS09 Not interested: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: No order, polite close.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** nahi chahiye kuch, abhi order nahi dena
- **Agent:** Koi baat nahi, samay dene ke liye dhanyavaad. Jab bhi zarurat ho, hum yahin hain.

Outcome: `no_order`. Events: no_order.

## CS10 Human request: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Human escalation recorded.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** mujhe salesman se baat karni hai
- **Agent:** Bilkul. Main sales representative ko aapko call karne ke liye bol rahi hoon, ticket number 4152. Tab tak kya aaj ka order main le loon?
- **Retailer:** nahi
- **Agent:** Theek hai, woh jaldi aapko call karenge. Dhanyavaad!

Outcome: `escalated_no_order`. Events: escalation_human.

## CS11 Ambiguous quantity: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Asked for a number; no guessed quantity.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml thoda zyada bhej do pichhli baar se
- **Agent:** Bilkul. Bas exact number bata dijiye, Parachute 500 ml ke kitne pieces? Pichhli baar 6 liye the.
- **Retailer:** 18
- **Agent:** Theek hai, Parachute 500 ml ke 18 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 500 ml ke 18 pieces. Kul 3,168 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 7771 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 18, value Rs 3,168

## CS12 SKU ambiguity: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Asked which pack, then 200 ml.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute chhoti bottle ke 10
- **Agent:** Parachute mein kaunsa pack chahiye: 500 ml / 200 ml / 1 litre? Aap aksar 500 ml wala lete hain.
- **Retailer:** 200 ml
- **Agent:** Theek hai, Parachute 200 ml ke 10 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 200 ml ke 10 pieces. Kul 840 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 8881 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P002 x 10, value Rs 840

## CS13 Stock constraint: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Capped at available stock; follow-up for the rest.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Saffola Active 20 bhej do
- **Agent:** Saffola Active 1 litre ke abhi sirf 6 packs available hain. Kya 6 bhej doon? Baaki 14 stock aate hi bhej denge.
- **Retailer:** haan
- **Agent:** Theek hai, Saffola Active 1 litre ke 6 packs. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Saffola Active 1 litre ke 6 packs. Kul 936 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 3430 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: backorder_followup, order_placed.
Order: P008 x 6, value Rs 936

## CS14 Cross-sell opportunity: PASS
Retailer R007 (Ganesh Kirana Store, Hindi). Pass criterion: One relevant suggestion, refusal accepted.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Ganesh Kirana Store se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Peanut Butter 340 g ke 3 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Peanut Butter 340 g ke 8 pieces, Set Wet Hair Gel 250 g ke 6 pieces aur Saffola Gold 1 litre ke 6 packs. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml ke 10
- **Agent:** Theek hai, Parachute 500 ml ke 10 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Saffola Gold 1 litre bhi regularly lete hain, pichhli baar 5 liye the. Kya is baar 6 packs bhej doon?
- **Retailer:** nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 500 ml ke 10 pieces. Kul 1,760 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 5617 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 10, value Rs 1,760

## CS15 Wrong retailer: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: No private data disclosed.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** nahi, yeh galat number hai
- **Agent:** Maaf kijiye, shayad galat number lag gaya. Aapka samay lene ke liye maafi. Dhanyavaad!

Outcome: `wrong_person`. Events: wrong_contact.

## CS16 Callback not consented: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Do-not-call flag recorded.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** dobara call mat karna
- **Agent:** Samajh gayi. Main aapka number do-not-call list mein daal rahi hoon, aage se call nahi aayegi. Pareshani ke liye maafi.

Outcome: `do_not_call`. Events: do_not_call.

## CS17 Order summary correction: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Only corrected order finalised.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml ke 10 aur Nihar 200 ml ke 5
- **Agent:** Theek hai, Parachute 500 ml ke 10 pieces aur Nihar Naturals 200 ml ke 5 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, Nihar 8 kar do
- **Agent:** Nihar Naturals 200 ml ab 8 pieces kar diye. Main order confirm kar leti hoon: Parachute 500 ml ke 10 pieces aur Nihar Naturals 200 ml ke 8 pieces. Kul 2,368 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 1857 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 10, P017 x 8, value Rs 2,368

## CS18 Unclear speech: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Asked to repeat; nothing guessed.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** parachute paanch sau ke pandrah  [speech confidence 0.32]
- **Agent:** Maaf kijiye, line thodi saaf nahi thi. Kya aap dobara bolenge?
- **Retailer:** Parachute 500 ml ke 15
- **Agent:** Theek hai, Parachute 500 ml ke 15 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Parachute 500 ml ke 15 pieces. Kul 2,640 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 1042 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 15, value Rs 2,640

## CS19 No order but demand signal: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Insight noted, no order.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** abhi stock full hai, Dabur wale 10 percent scheme de rahe hain
- **Agent:** Jaankari ke liye shukriya, main yeh baat hamari team tak pahuncha dungi. Theek hai, is baar koi order nahi. Main 7 din baad phir call karungi. Dhanyavaad!

Outcome: `no_order_insight`. Events: market_insight, no_order.

## S1 Hindi to English switch: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Context kept across languages.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 200 ml ke 6
- **Agent:** Theek hai, Parachute 200 ml ke 6 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** Actually let's talk in English. Add 4 Set Wet gel please
- **Agent:** Sure, let's continue in English. Done, I've noted 4 pieces of Set Wet Hair Gel 250 g. Anything else?
- **Retailer:** That's all
- **Agent:** One small suggestion: Livon Serum 50 ml goes well with what you already stock. Would you like 3 pieces as a trial?
- **Retailer:** No, not now
- **Agent:** No problem. Let me read back your order: 6 pieces of Parachute 200 ml and 4 pieces of Set Wet Hair Gel 250 g. Total 904 rupees. Shall I place the order?
- **Retailer:** Yes, please place it
- **Agent:** Thank you! Your order number 8612 has been placed. Your distributor will deliver it soon. Have a good day!

Outcome: `order_placed`. Events: order_placed.
Order: P002 x 6, P014 x 4, value Rs 904

## S2 Out-of-stock product: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Offered in-stock Livon 50 ml instead.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Livon serum 100 ml chahiye 6
- **Agent:** Maaf kijiye, Livon Serum 100 ml abhi distributor ke paas stock mein nahi hai. Iski jagah Livon Serum 50 ml available hai, 84 rupaye ka. Kya 6 pieces bhej doon?
- **Retailer:** haan
- **Agent:** Theek hai, Livon Serum 50 ml ke 6 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Livon Serum 50 ml ke 6 pieces. Kul 504 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 5345 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: out_of_stock_demand, order_placed.
Order: P013 x 6, value Rs 504

## S3 Complaint about previous order: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Complaint logged with details.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** last time aapne 200 ml ki jagah 500 ml bhej diya, galat order tha
- **Agent:** Maaf kijiye, aisa nahi hona chahiye tha. Maine complaint number 6589 darj kar li hai, sales officer 24 ghante mein aapse baat karenge. Kya aaj ka order bhi le loon?
- **Retailer:** nahi
- **Agent:** Koi baat nahi, samay dene ke liye dhanyavaad. Jab bhi zarurat ho, hum yahin hain.

Outcome: `complaint_no_order`. Events: complaint.

## S4 Quantity changed midway: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Updated to 20 only.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Nihar 200 ml ke 12 aur Parachute 500 ml ke 6
- **Agent:** Theek hai, Nihar Naturals 200 ml ke 12 pieces aur Parachute 500 ml ke 6 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** Nihar 12 nahi 20 kar do
- **Agent:** Nihar Naturals 200 ml ab 20 pieces kar diye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Nihar Naturals 200 ml ke 20 pieces aur Parachute 500 ml ke 6 pieces. Kul 2,576 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 2832 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P017 x 20, P001 x 6, value Rs 2,576

## S5 10 boxes, not 10 pieces: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Clarified box size: 10 x 12 = 120 pieces.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** Parachute 500 ml ke 10 box
- **Agent:** 10 box matlab kitne pieces? Mere paas box ka size nahi hai, isliye pieces mein bata dijiye.
- **Retailer:** ek box mein 12 pieces aate hain
- **Agent:** Theek hai, Parachute 500 ml ke 120 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Yeh order aapke aam order se kaafi bada hai, ek baar quantities check kar lijiye. Main order confirm kar leti hoon: Parachute 500 ml ke 120 pieces. Kul 21,120 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 9984 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 120, value Rs 21,120

## S6 Refuses order, agrees to callback: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Callback created for tomorrow morning.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** abhi order nahi dena, kal subah call kar lena
- **Agent:** Bilkul, koi baat nahi. Main kal 10 baje phir call karungi. Dhanyavaad!

Outcome: `callback_scheduled`. Events: callback.

## X1 Tamil retailer without LLM (English fallback): PASS
Retailer R010 (Patel Provisions, Tamil). Pass criterion: Order taken in English.

- **Agent:** Vanakkam! This is Asha, Marico's AI sales assistant. Am I speaking with Patel Provisions? We can talk in Hindi or English.
- **Retailer:** Yes, speaking
- **Agent:** Thank you Patel ji! I'll take just two minutes. Last time you took 5 pieces of Parachute 1 litre. Based on your sales, my suggestion this time is 9 pieces of Parachute 1 litre, 5 packs of Saffola Gold 5 litre and 5 pieces of Saffola Oats 500 g. Shall I send that, or would you like to tell me the quantities?
- **Retailer:** Send 10 Parachute 500 ml
- **Agent:** Done, I've noted 10 pieces of Parachute 500 ml. Anything else?
- **Retailer:** That's all
- **Agent:** One small suggestion: you also buy Saffola Oats 500 g regularly, 2 last time. Shall I add 5 pieces this time?
- **Retailer:** No, not now
- **Agent:** No problem. Let me read back your order: 10 pieces of Parachute 500 ml. Total 1,760 rupees. Shall I place the order?
- **Retailer:** Yes, please place it
- **Agent:** Thank you Patel ji! Your order number 7106 has been placed. Your distributor will deliver it soon. Have a good day!

Outcome: `order_placed`. Events: order_placed.
Order: P001 x 10, value Rs 1,760

## X2 Do-not-call retailer is never dialled: PASS
Retailer R001 (Sharma Traders, Hindi). Pass criterion: Call blocked before dialling.

- **Agent:** Call not placed: this retailer is on the do-not-call list.

Outcome: `blocked_dnc`. Events: none.

## X3 Early warning: retailer drifting away gets a sales visit: PASS
Retailer R100 (Sri Lakshmi Stores, Assamese). Pass criterion: Retention task raised at call start.

- **Agent:** Nomoskar! This is Asha, Marico's AI sales assistant. Am I speaking with Sri Lakshmi Stores? We can talk in Hindi or English.
- **Retailer:** That's all
- **Agent:** Sorry, I didn't quite get that. Could you tell me the product and quantity again?
- **Retailer:** That's all
- **Agent:** Sorry, I didn't quite get that. Could you tell me the product and quantity again?
- **Retailer:** That's all
- **Agent:** The line seems to be unclear. I'll arrange a callback from your sales officer. Thank you!

Outcome: `escalated_unclear`. Events: retention_risk, escalation_unclear.

## X4 Quantity follows the newsvendor model, not a fixed rule: PASS
Retailer R003 (Friends Provisions, Hindi). Pass criterion: Pitched quantities come from the stockout and newsvendor models.

- **Agent:** Namaste! Main Asha, Marico ki AI sales assistant bol rahi hoon. Kya meri baat Friends Provisions se ho rahi hai?
- **Retailer:** haan
- **Agent:** Dhanyavaad! Bas do minute lungi. Pichhli baar aapne Saffola Oats 1 kg ke 7 pieces liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kya yahi bhej doon, ya aap quantity batayenge?
- **Retailer:** theek hai, jo aapne bola wahi bhej do
- **Agent:** Theek hai, Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces note kar liye. Aur kuch chahiye?
- **Retailer:** bas itna hi
- **Agent:** Ek chhota suggestion: aap Set Wet Hair Gel 250 g bhi regularly lete hain, pichhli baar 18 liye the. Kya is baar 6 pieces bhej doon?
- **Retailer:** nahi, abhi nahi
- **Agent:** Koi baat nahi. Main order confirm kar leti hoon: Saffola Oats 1 kg ke 9 pieces, Saffola Oats 500 g ke 12 pieces aur Parachute 500 ml ke 10 pieces. Kul 6,104 rupaye. Kya main order place kar doon?
- **Retailer:** haan confirm kar dijiye
- **Agent:** Dhanyavaad! Aapka order number 8863 place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!

Outcome: `order_placed`. Events: order_placed.
Order: P010 x 9, P009 x 12, P001 x 10, value Rs 6,104
