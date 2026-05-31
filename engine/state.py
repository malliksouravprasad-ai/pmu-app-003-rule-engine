"""Session state for APP-003 Rule Engine."""
import streamlit as st
import pandas as pd
from .rule_model import RuleJob, Rule

_KEY_DF      = "re_dataframe"
_KEY_JOB     = "re_job"
_KEY_RESULTS = "re_results"    # list of RuleResult
_KEY_CALC_DF = "re_calc_df"    # df with calculated columns added


def init_state():
    for key, default in [
        (_KEY_JOB, RuleJob()), (_KEY_DF, None),
        (_KEY_RESULTS, None), (_KEY_CALC_DF, None),
    ]:
        if key not in st.session_state:
            st.session_state[key] = default


def reset_state():
    st.session_state[_KEY_JOB]     = RuleJob()
    st.session_state[_KEY_DF]      = None
    st.session_state[_KEY_RESULTS] = None
    st.session_state[_KEY_CALC_DF] = None


def get_df() -> pd.DataFrame:
    return st.session_state.get(_KEY_DF)


def set_df(df):
    st.session_state[_KEY_DF] = df


def get_job() -> RuleJob:
    return st.session_state.get(_KEY_JOB, RuleJob())


def set_job(job: RuleJob):
    st.session_state[_KEY_JOB] = job


def get_results():
    return st.session_state.get(_KEY_RESULTS)


def set_results(results):
    st.session_state[_KEY_RESULTS] = results


def get_calc_df():
    return st.session_state.get(_KEY_CALC_DF)


def set_calc_df(df):
    st.session_state[_KEY_CALC_DF] = df


def add_rule(rule: Rule):
    job = get_job()
    job.rules.append(rule)
    set_job(job)
    set_results(None)


def remove_rule(rule_id: str):
    job = get_job()
    job.rules = [r for r in job.rules if r.rule_id != rule_id]
    set_job(job)
    set_results(None)


def has_data() -> bool:
    df = get_df()
    return df is not None and len(df) > 0


def has_rules() -> bool:
    return len([r for r in get_job().rules if r.enabled]) > 0


def has_results() -> bool:
    return get_results() is not None
