# Week 4 Data Quality and Bias Report

## Activity 1: Project context

### 1.1 Project purpose

MyHome Electricity Calculator helps users understand their home electricity consumption and estimate bills, with AI recommendations to save energy. It has two separate features: the **Home Energy Calculator** and the **Estimated Bill Calculator**. The Home Energy Calculator lets users enter their house details, rooms and electrical appliances, and calculates estimated electricity consumption from appliance wattage, quantity and daily usage hours. The Estimated Bill Calculator lets users select their electricity tariff type and enter their billing period, electricity consumption and other required details to estimate their electricity bill.

### 1.2 Two application requirements

| ID | Requirement |
|---|---|
| FR3 | Calculate estimated daily and monthly electricity consumption for the Home Energy Calculator using appliance wattage, quantity and usage duration. |
| FR5 | Allow users to select a tariff type and enter the required billing information in the Estimated Bill Calculator, then calculate an estimated electricity bill using documented tariff rates and assumptions. |

### 1.3 Data sources and data types

| Data source | Data type | Why it is needed |
|---|---|---|
| OpenDOSM Monthly Electricity Consumption Dataset | Structured data (CSV) | To show monthly electricity consumption trends and comparison between different sectors |
| Energy Commission Electricity Pricing Framework | Reference information | To understand the electricity pricing structure and tariff |
| TNB Energy Savings at Home | Energy saving guidelines | To support AI recommendations and provide suggestions |
| Electricity Pricing Framework | Tariff information | To obtain electricity tariff information |

## Activity 2: Data quality assessment

| Dimension | Finding | Impact |
|---|---|---|
| Completeness | No missing values were found in the 612 rows and 3 columns. | Data can be used without handling missing values. |
| Consistency | The dataset uses the same three columns for all records. The variables have consistent data types. | Easier to prepare and analyse. |
| Accuracy | Data comes from the official OpenDOSM source, but values were not fully compared with another source. | The accuracy of every consumption value cannot be fully confirmed yet. |
| Timeliness | The dataset contains monthly electricity records from 2018 until June 2026. | Older data may not fully represent the latest electricity consumption trends. |
| Uniqueness | No duplicate rows were found. | No records need to be removed. |

## Activity 3: Data validation rules

| Rule | Problem | Condition | Result | Action |
|---|---|---|---|---|
| Check for missing values | Missing values may affect the results of electricity consumption analysis. | All required columns must have zero missing values. | No missing values were found. | Check the original source if missing values appear. |
| Check for negative consumption | Negative consumption values may indicate incorrect or unusual data. | Consumption values must be greater than or equal to zero. | No negative consumption values were found. | Check unusual records against the original source before changing or removing them. |

## Activity 4: Coverage and potential bias

### 4.1 Coverage findings

| Coverage | User need | Finding |
|---|---|---|
| Domestic electricity consumption | Users may want to understand electricity consumption trends in the domestic sector. | The dataset provides domestic sector information, but it does not show the electricity usage of individual households or their appliances. |
| Commercial electricity consumption | Users may want to understand electricity consumption trends in the commercial sector. | The dataset provides commercial sector information, but it does not contain detailed information about individual businesses. |

### 4.2 Potential bias

A potential bias risk is **representation bias**. The dataset provides electricity consumption information at sector level and does not represent every household's electricity usage or appliance habits. This may affect the system if national electricity consumption data is used to make conclusions about individual households. The system should therefore use the appliance information entered by each user instead of using national data to estimate personal electricity consumption.

## Activity 5: Responsible data practices

The project uses information from OpenDOSM, TNB, MyEnergyStats and Suruhanjaya Tenaga. The dataset can be traced through the OpenDOSM official data catalogue. It contains sector-level energy consumption information and no personal information. However, users may enter household and billing information when using the calculator, and this information should be protected. The project uses publicly available information from official sources, but the licence and usage conditions of each source should be checked before use. The project will avoid collecting unnecessary personal information, protect stored household and billing information, and check tariff information before using it so that it stays reliable.

### Data governance statement

The project will use data from trusted sources and keep a record of where the data comes from. Personal information will only be collected when needed. Data will also be checked before it is used for calculations or AI recommendations.

## Activity 6: Engineering decision

### Decision: GO WITH CONDITIONS

The OpenDOSM dataset passed the initial missing-value and negative-consumption checks, and no duplicate rows were found. However, the tariff information for the Estimated Bill Calculator needs to be checked against the correct official tariff rates before it is used.

**Two improvements (conditions):**

1. **Check and update data sources.** Check the latest OpenDOSM records, and make sure tariff rates and categories follow the official tariff sources.
2. **Improve data validation.** Check that the appliance wattage, quantity and usage hours in the Home Energy Calculator are valid. Check that the required billing information and selected tariff in the Estimated Bill Calculator are complete.

## Appendix

Figures in the original PDF: Figure 1, first 20 rows of the OpenDOSM dataset; Figure 2, missing values and duplicate check; Figure 3, negative consumption check; Figure 4, data type for each variable.

## Clarification added for later topics (2026-12-29)

After this report, the design was refined so that the **Home Energy Calculator reports kWh only**, and all tariff and RM calculations belong to the **Estimated Bill Calculator**. The AI assistant never states an RM amount. This does not change the Week 4 findings or the gate decision. The OpenDOSM dataset supports national trend views (FR8) and is not an input to the AI model task in Topics 5 and 6.
