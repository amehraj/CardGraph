# Identity and relationships (gemini-3.5-flash-lite)

## Identity

| Card | Extracted name | Name ok | Extracted organisation | Organisation ok |
|---|---|---|---|---|
| hf_chronos_2 | Chronos-2 | yes | Amazon | yes |
| hf_chronos_datasets | Chronos datasets | yes | autogluon | yes |
| hf_deepseek_v4_pro | DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence | no | DeepSeek | yes |
| hf_fineweb | FineWeb | yes | HuggingFaceFW | yes |
| hf_fleurs | FLEURS | yes | pytorch | no |
| hf_qwen3_0_6b | Qwen3-0.6B | yes | - | no |
| kaggle_llama_3_2 | Llama 3.2 | yes | Meta | yes |
| kaggle_perch | Perch (google/bird-vocalization-classifier) | yes | Google | yes |
| kaggle_segment_anything | Segment Anything | yes | Meta | yes |
| mg_gemini_robotics_er_2 | Gemini Robotics ER 2 | yes | Google DeepMind | yes |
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
| ACCESS_AI_MODEL | 7 | 7 | 7 | 7 | 1.0 | 1.0 |
| ACCESS_DATA | 2 | 2 | 2 | 2 | 1.0 | 1.0 |
| ASSIGNED_USER | 1 | 0 | 0 | 0 | - | 0.0 |
| HAS_ACCESS | 9 | 9 | 9 | 9 | 1.0 | 1.0 |
| HAS_FUNCTION | 14 | 13 | 13 | 13 | 1.0 | 0.93 |
| SOFTWARE_USER_ROLE_TYPE_OF | 5 | 5 | 5 | 5 | 1.0 | 1.0 |
| TRAINED_ON | 1 | 1 | 1 | 1 | 1.0 | 1.0 |
| all | 39 | 37 | 37 | 37 | 1.0 | 0.95 |

## By group

| Group | Gold | Found | Extracted | Correct | Precision | Recall |
|---|---|---|---|---|---|---|
| Software_Component values (functions, access roles) | 23 | 22 | 22 | 22 | 1.0 | 0.96 |
| Software_User values (roles) | 5 | 5 | 5 | 5 | 1.0 | 1.0 |
| References between cards | 11 | 10 | 10 | 10 | 1.0 | 0.91 |
| Attribute values, all cards (real cards from summary.json) | 99 | 72 | 159 | 136 | 0.86 | 0.73 |

## Wrong attribute values of the authored cards by C3 flag

Flagged: fewer than 60 % of the runs agree on the field (with k = 3, no two runs); not flagged: at least two of three runs agree.

| Fields | Wrong values |
|---|---|
| flagged | 0 of 0 |
| not flagged | 0 of 27 |

Differences:

- biodiversity_monitor HAS_FUNCTION: missing insert record
- customer_1 ASSIGNED_USER: missing support_agent_1
