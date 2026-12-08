# Identity and relationships (gpt-6-luna)

## Identity

| Card | Extracted name | Name ok | Extracted organisation | Organisation ok |
|---|---|---|---|---|
| hf_chronos_2 | Chronos-2 | yes | - | no |
| hf_chronos_datasets | Chronos datasets | yes | - | no |
| hf_deepseek_v4_pro | DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence | no | - | no |
| hf_fineweb | 🍷 FineWeb | yes | HuggingFaceFW | yes |
| hf_fleurs | FLEURS | yes | - | no |
| hf_qwen3_0_6b | Qwen3-0.6B | yes | - | no |
| kaggle_llama_3_2 | Llama 3.2 | yes | Meta | yes |
| kaggle_perch | Perch | yes | Google | yes |
| kaggle_segment_anything | Segment Anything | yes | Meta AI Research, FAIR | no |
| mg_gemini_robotics_er_2 | Gemini Robotics ER 2 | yes | - | no |
| ngc_audio2emotion | Audio2Emotion (A2E) | yes | NVIDIA | yes |
| analyst_1 | Analyst 1 | yes | - | - |
| customer_1 | Customer 1 | yes | - | - |
| support_agent_1 | Support Agent 1 | yes | - | - |
| sustainability_officer_1 | Sustainability Officer 1 | yes | - | - |
| warehouse_operator_1 | Warehouse Operator 1 | yes | - | - |
| biodiversity_monitor | Biodiversity Monitor | yes | - | - |
| call_emotion_analyzer | Call Emotion Analyzer | yes | - | - |
| customer_chat_service | Customer Chat Service | yes | - | - |
| demand_forecasting_service | Demand Forecasting Service | yes | - | - |
| operations_report_writer | Operations Report Writer | yes | - | - |
| picking_robot_controller | Picking Robot Controller | yes | - | - |
| shelf_image_inspector | Shelf Image Inspector | yes | - | - |

## Relationships

| Relationship | Gold | Found | Extracted | Correct | Precision | Recall |
|---|---|---|---|---|---|---|
| ACCESS_AI_MODEL | 7 | 6 | 6 | 6 | 1.0 | 0.86 |
| ACCESS_DATA | 2 | 2 | 2 | 2 | 1.0 | 1.0 |
| ASSIGNED_USER | 1 | 0 | 0 | 0 | - | 0.0 |
| HAS_ACCESS | 9 | 9 | 9 | 9 | 1.0 | 1.0 |
| HAS_FUNCTION | 14 | 14 | 15 | 14 | 0.93 | 1.0 |
| SOFTWARE_USER_ROLE_TYPE_OF | 5 | 5 | 5 | 5 | 1.0 | 1.0 |
| TRAINED_ON | 1 | 1 | 1 | 1 | 1.0 | 1.0 |
| all | 39 | 37 | 38 | 37 | 0.97 | 0.95 |

## By group

| Group | Gold | Found | Extracted | Correct | Precision | Recall |
|---|---|---|---|---|---|---|
| Software_Component values (functions, access roles) | 23 | 23 | 24 | 23 | 0.96 | 1.0 |
| Software_User values (roles) | 5 | 5 | 5 | 5 | 1.0 | 1.0 |
| References between cards | 11 | 9 | 9 | 9 | 1.0 | 0.82 |
| Attribute values, all cards (real cards from summary.json) | 99 | 91 | 247 | 205 | 0.83 | 0.92 |

## Wrong attribute values of the authored cards by C3 flag

Flagged: fewer than 60 % of the runs agree on the field (with k = 3, no two runs); not flagged: at least two of three runs agree.

| Fields | Wrong values |
|---|---|
| flagged | 1 of 3 |
| not flagged | 0 of 26 |

Differences:

- operations_report_writer ACCESS_AI_MODEL: missing hf_deepseek_v4_pro
- operations_report_writer HAS_FUNCTION: extra write report
- customer_1 ASSIGNED_USER: missing support_agent_1
