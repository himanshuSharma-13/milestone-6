-- Run after granting the three roles to the same user and mapping that user to TEAM_A.
USE DATABASE PIP_QUALITY;
USE WAREHOUSE PIP_WH;
-- Disable secondary roles so a broader grant cannot hide a missing permission.
USE SECONDARY ROLES NONE;
USE ROLE ASSESSMENT_ADMIN;
-- Admin should see all cases and real identifiers.
SELECT CURRENT_ROLE() role_name, COUNT(*) visible_cases,
  COUNT(DISTINCT team_id) visible_teams FROM CORE.FACT_CASE;
SELECT CURRENT_ROLE() role_name, claimant_name, ni_number, date_of_birth,
  health_condition FROM CORE.DIM_CLAIMANT LIMIT 1;
USE ROLE QA_REVIEWER;
-- QA should see all cases, with direct identifiers redacted or NULL.
SELECT CURRENT_ROLE() role_name, COUNT(*) visible_cases,
  COUNT(DISTINCT team_id) visible_teams FROM CORE.FACT_CASE;
SELECT CURRENT_ROLE() role_name, claimant_name, ni_number, date_of_birth,
  health_condition FROM CORE.DIM_CLAIMANT LIMIT 1;
USE ROLE ASSESSOR_TEAM_VIEWER;
-- With a TEAM_A mapping, this count should include only TEAM_A cases.
SELECT CURRENT_ROLE() role_name, COUNT(*) visible_cases,
  COUNT(DISTINCT team_id) visible_teams FROM CORE.FACT_CASE;
-- Team viewer has no direct permission on CORE.DIM_CLAIMANT; this query should fail.
SELECT CURRENT_ROLE() role_name, claimant_name, ni_number, date_of_birth,
  health_condition FROM CORE.DIM_CLAIMANT LIMIT 1;
