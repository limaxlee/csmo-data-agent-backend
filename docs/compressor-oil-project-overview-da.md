# DA 에어컨 압축기 유면 변동 분석 자동화 — Project Overview

_Compiled 2026-12-09 from the Confluence page, two PPT decks, two group chats and the email threads (12/1 – 12/3). Explanations of the domain and of terms are added for someone new to the project. Items marked **(inferred)** are my reading of the context and should be confirmed._

## 1. Summary

Build a system that reads the oil level in an air-conditioner compressor's sight glass from CCTV video using AI, and automatically produces the oil-height-over-time graph.

- **Customer (적용처):** DA 원류품질그룹 — contact 최선보 프로
- **Owner:** 검사S/W그룹(생기연), 장지용 파트장's part — lead 신승호
- **Platform:** DICE (in-house AI Vision Platform)
- **Today:** a person looks at the images and records the level in Excel by hand

## 2. Domain basics

### What is 유면?

**유면 (油面)** means "oil surface" or oil level: 유 (油) is oil, 면 (面) is surface. Here it is the height of the lubricating oil sitting inside the compressor.

### What is the compressor and why does it have oil?

The **압축기 (compressor)** is the part of an air conditioner that compresses the refrigerant gas and pushes it around the system. It has fast-moving metal parts, so it holds a pool of lubricating oil at the bottom. If there is not enough oil, the parts wear and the compressor fails.

### What is the sight glass?

The **사이트 글라스 (sight glass)** is a small glass window on the compressor body. You can see the oil through it. The line where the oil ends is the 유면, and its height in the window is what this project measures. The PPT calls this spot the "압축기 유면 확인부".

### Why does the level change (유면 변동)?

- **냉매 (refrigerant) mixes into the oil.** Refrigerant dissolves into the oil, especially when the compressor is off or cold. This dilutes the oil and raises the apparent level.
- **Refrigerant boils out of the oil.** When the compressor starts and the pressure drops, dissolved refrigerant boils out and the oil foams.
- **Oil leaves the compressor.** Some oil is carried out with the refrigerant into the pipes and has to return. If it returns slowly, the level drops.

The PPT summarizes this as "오일내 냉매 침투시 변동". How much each effect matters depends on operating conditions, which is why DA tests several of them.

### The four states the model must recognize

| Class | What the window shows | Value |
|---|---|---|
| Full | Oil covers the whole window | 100% |
| Empty | No oil visible | 0% |
| Measure | The oil line is visible inside the window | Height is measured |
| Bubble | The oil is foaming, no clear line | Unmeasurable |

### How the test is run today

1. The 세트 (the air-conditioner unit) and a camera are installed in a 챔버 (environmental test chamber).
2. The chamber runs at the test condition and the sight glass is filmed in real time, about 3 hours per test.
3. Images are captured at intervals (every 30 s for the first 50 samples, then every 1 min).
4. A person compares each image against reference images per oil height, writes the value into Excel, and evaluates the result.

### Operating conditions mentioned

- **냉방 / 난방:** cooling mode / heating mode.
- **저온 / 고온:** low / high ambient temperature.
- **단속 (운전):** intermittent operation, where the compressor cycles on and off. Start and stop moments are when the oil level moves most.
- Example from the data: "냉방 저온단속" is cooling mode, low temperature, intermittent operation.

## 3. Why the project exists

- Reviewing the images by eye is slow: 3 days per 16-unit test (PPT) or 5 days (Confluence). The two sources disagree.
- Tests happen 2–3 times a year.
- Claimed benefit: about ₩4,000,000 a year saved (3-test basis). This is small.
- Per the 12/3 meeting, the schedule is not urgent.

## 4. Goals

1. Capture sight-glass images from the lab CCTV automatically.
2. Classify each image as Full, Empty, Bubble or Measure.
3. For Measure images, segment the glass ROI and the oil surface, and compute the height.
4. Save height values and state images.
5. Draw the height-over-time graph, preferably in real time during the test, or immediately when the test ends.
6. Provide a monitoring dashboard and an auto-generated report of oil history and abnormal intervals.

**Success criterion:** accuracy at or above the manual analysis ("사업부 수기 분석 수준 이상"), working across operating conditions.

## 5. How the system would work

This is the pipeline implied by the proof of concept and the milestones. The height formula is my suggestion, not something stated in the material.

1. **Capture.** Grab a frame from the CCTV feed at the sampling interval and crop it to the sight glass.
2. **Classify.** A classification model labels the frame Full, Empty, Bubble or Measure.
3. **Segment (Measure only).** One segmentation model finds the glass area (ROI). Another finds the oil area or oil line.
4. **Compute height.** Height % = (glass bottom − oil line) ÷ (glass bottom − glass top) × 100, in pixels. Full is 100, Empty is 0, Bubble has no value.
5. **Store.** Save timestamp, class, height and the image.
6. **Display.** Plot height against time, live. After the test, produce the report.

## 6. How the project reached this team

| Date | Event |
|---|---|
| 12/1 | 함종헌 프로 shares the feasibility review with DA: option 1 (existing CCTV video + DICE) and option 2 (new optics) |
| 12/2 | 최선보 프로 rejects option 2 (at least 12 units needed, cost and maintenance too high), picks option 1, asks for real-time graphing |
| 12/2 | 고재필 파트장 hands the item to 장지용 파트장, since it reduces to video-only measurement, Excel logging and graphing |
| 12/2 | 장지용 파트장 accepts and asks 신승호 to talk to 함종헌 and 송찬호, then proceed with DA |
| 12/3 | Kickoff Knox meeting with 최선보; remote access to the 유면 PC sorted out |

Context: DA has a set of quality-verification automation items, with 자동화기술G as the contact window. 검사S/W그룹 had three of them: LCD inspection (DA will do it themselves), refrigerator door gap/step measurement (still under review) and this one (item 3).

DA's reason for wanting real time: attaching videos after the test would take longer because there are many test items and videos.

## 7. People

| Person | Team | Role here |
|---|---|---|
| 신승호 | 검사S/W그룹(생기연) | Project lead on our side |
| 이상호 | 검사S/W그룹(생기연) | Member |
| 알레노바 마르쟌 | 검사S/W그룹(생기연) | Member |
| 장지용 파트장 | 검사S/W그룹(생기연) | Accepted the project for the part |
| 함종헌 프로 | 검사S/W그룹(생기연) | Did the original feasibility review and DICE proof of concept |
| 송찬호 프로 | 검사S/W그룹(생기연) | Co-reviewer of the original items |
| 고재필 파트장 | 검사S/W그룹(생기연) | Handed the item over |
| 최선보 프로 | 원류품질그룹(DA) | Customer contact; owes the Excel program and benefit figures |
| 홍정국 프로 | HVAC개발2그룹(DA) | Provided the 유면 PC details |

## 8. What already exists

### DICE proof of concept (함종헌)

- Source video: `HRX-835_..._Cam01_20260830_10시~11시 20마력 1번 압축기.avi`, which is one hour of camera 1 on 2026-08-30, compressor no. 1 of a 20 HP unit.
- Reference data: `260830_유면 캡쳐_7. 냉방 저온단속.xlsx`, the manual results for the same day.
- Classification: 120 images — Full 24, Bubble 11, Measure 85. No Empty samples.
- Segmentation: 29 ROI labels, 85 height labels.
- Result: similar to the manual data (manual 09:43–10:43 vs test 10:00–11:00).
- Conclusions: the oil line must be clearly visible in the video, every test must produce similar-looking video, and more varied training data is needed.

### Optics test (option 2, rejected)

- Camera: Basler acA2040-90uc. Lenses: Tamron 12 mm and 25 mm.
- Lighting: square UV light, ring lights (low angle and diffused).
- Distances: WD 300 mm, LWD 130 mm and 300 mm.
- The sample oil had a lot of fluorescent dye, so the level was visible even without lighting, and UV light made it stronger. In real tests refrigerant mixes in and may weaken this.
- Durability in the chamber (-30 to 58 °C, 0–80% humidity) and mounting fixtures were unverified.
- Not being pursued, but the visibility findings still apply to the CCTV approach.

### 유면 PC

- Location: 고낙차동 7층
- Spec: Intel Xeon W-2123 3.60 GHz, 16 GB RAM, Quadro P2000
- Shared with other users
- Runs SmartViewer to view the oil-level recordings (it has its own separate login)
- Connection details are in 신승호's email of 12/3 16:40. The password in the earlier emails is a typo.

### Remote access notes (from the 12/3 chats)

- Remote desktop failed all morning with "logon attempt failed". The cause was the wrong password, not the network.
- The firewall team (PC 도움방, 수원) found no logs, because the traffic is internal and does not pass the firewall.
- Too many wrong attempts lock the account. It unlocked after a few minutes.
- Escort remote support only connects if the PC side has enabled "원격지원 받기" first.
- 신승호 mentioned a PC setting from 정욱님 that fixed a similar connection problem elsewhere. The chat does not say what it is.

## 9. Requirements from the 12/3 meeting

- Measurement interval today: every 30 s for the first 50 samples at start-up, then every 1 min.
- Up to 6 CCTV cameras can be connected at once.
- A real-time graph display in the UI is preferred.
- Camera setup: about 50–60 cm away, zoomed, surrounding area cropped out, lighting positioned.
- "원형 유량계가 다수, 우선순위 높음": round-type gauges are the majority and the top priority. 유량계 literally means flow meter; here it most likely means the round sight glass **(inferred)**.
- 최선보 프로 will send the Excel program and the benefit figures (test count, manual hours, cost).

## 10. Schedule

| Milestone | Due | Work |
|---|---|---|
| Feasibility test | 2026-12-31 | CCTV image capture program; apply the model to test video and compare with manual data |
| Labeling and training (DICE) | 2027-01-31 | Classification and segmentation labeling; training data across operating conditions; accuracy improvement |
| Data storage and real-time graph | 2027-03-31 | Real-time height data storage, time-series dashboard, auto report |
| Field application, validation, stabilization | 2027-04-30 | Apply in the lab, validate against manual results, fix false detections across conditions |

## 11. Next steps (for the 12/31 milestone)

Individual roles are not assigned anywhere in the material. Confirm the split with 신승호 first.

- [ ] Ask 신승호 how work is divided between the three members
- [ ] Read `DA Global CS팀 품질 검증 시험 자동화 협업 검토_261027.pptx` and `[DA] 에어컨 압축기 유면 변동 분석 자동화_검토_261201.pptx`
- [ ] Get 함종헌's DICE project, labels and trained model
- [ ] Get DICE access
- [ ] Log into the 유면 PC and work out how to pull frames (recorder stream, or SmartViewer recordings)
- [ ] Get the Excel program and past manual results from 최선보 to use as ground truth
- [ ] Write the capture script (30 s / 1 min sampling, crop to the sight glass)
- [ ] Run the existing model on a new video and compare with the manual numbers

## 12. Open questions

- How is "height" defined (% of glass, mm), and what error is acceptable?
- What does "사업부 수기 분석 수준 이상" mean as a number?
- Where does inference run? The 유면 PC is shared and has a weak GPU, and up to 6 cameras may run at once.
- Can a DICE model be exported for real-time inference outside the platform?
- Was the proof of concept done on a round sight glass?
- How will Empty be trained, given there are no samples yet?
- Should results be written into DA's existing Excel format?
- Which operating conditions have recorded video available for training?

## 13. Glossary

### Domain terms

| Term | Meaning |
|---|---|
| 유면 (油面) | Oil surface / oil level |
| 유면 변동 | Fluctuation of the oil level over time |
| 유면 높이 | Oil height, the value to measure |
| 유량 높이 | Used in milestone 3; appears to mean the same as 유면 높이 **(inferred)** |
| 압축기 | Compressor |
| 사이트 글라스 | Sight glass, the window for viewing the oil |
| 냉매 | Refrigerant |
| 윤활 | Lubrication |
| 세트 | The finished product unit under test |
| 챔버 | Environmental test chamber with controlled temperature and humidity |
| 마력 | Horsepower, the capacity rating of the unit (e.g. 20마력) |
| 냉방 / 난방 | Cooling / heating mode |
| 단속 | Intermittent (on/off cycling) operation |
| 16종/대 | 16 types/units of test |
| 형광 | Fluorescence; the oil contains a dye that glows under UV light |

### Work and organization terms

| Term | Meaning |
|---|---|
| 과제 | Project / assigned task |
| DA | Digital Appliances, the home-appliance business division |
| 사업부 | Business division; here it means DA. "사업부 데이터" is DA's manual results |
| 원류품질그룹 | Source Quality Group in DA, the customer |
| 생기연 | 생산기술연구소, the production technology research institute our group belongs to |
| 검사S/W그룹 | Inspection Software Group, our group |
| Best Reviewer | Appears to be the name of 장지용 파트장's part **(inferred)** |
| 파트장 / 그룹장 | Part leader / group leader |
| 프로 | Standard title for an employee |
| 창구 | Contact window, the team that fronts a collaboration |
| 고낙차동 | The building where the test PC is. 고낙차 means large height difference, so probably the building for testing units installed with a big height gap between them **(inferred)** |
| 공수 | Man-hours / effort |
| 육안 / 수기 | By eye / by hand |
| 시인성 | Visibility, how clearly the oil line can be seen |
| 정합성 | Agreement between our results and the manual results |
| 오검출 | False detection |
| 검토 | Review |
| 고도화 | Improving / refining (accuracy) |
| 안정화 | Stabilization |
| 취득 | Acquisition (of images) |
| 선행 분석 | Preliminary analysis |

### Vision and ML terms

| Term | Meaning |
|---|---|
| DICE | The in-house AI Vision Platform used for labeling and training |
| Classification (Cls.) | Assigning one label to a whole image |
| Segmentation (Seg.) | Marking which pixels belong to a region |
| ROI | Region of interest; here the glass area |
| 레이블링 | Labeling training data |
| 광학계 | Optical setup: camera, lens and lighting |
| WD | Working distance, lens to object |
| LWD | Light working distance, light to object |
| Focal 12 mm / 25 mm | Lens focal length; longer gives a narrower, more zoomed view |
| 링조명 | Ring light. Low Angle (LA) lights from the side; Diffused gives soft, even light |
| UV조명 | Ultraviolet light, makes the fluorescent oil glow |

### Tools and systems

| Term | Meaning |
|---|---|
| Knox | The company messenger and collaboration suite |
| Knox Meeting (녹스 미팅) | Its video meeting tool, which can also share a PC screen |
| Escort (에스코트) | Remote-support tool used to view and control another PC **(inferred)** |
| SmartViewer | CCTV viewing program on the 유면 PC, used to watch the recordings |
| HRX-835 | Appears in the video file name; looks like the CCTV recorder model **(inferred)** |
| PC 도움방 | IT helpdesk |
| 원격 데스크탑 | Windows Remote Desktop |
| File name dates | `260830` is 2026-08-30, `261201` is 2026-12-01 (YYMMDD) |