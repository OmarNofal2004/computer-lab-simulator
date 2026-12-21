"""Local, English-language Streamlit interface."""
from copy import deepcopy
import json
import re
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from config import default_config,validate_config
from probability import assignment_table,validate_distribution
from simulation import run_simulation
from metrics import calculate_metrics,per_computer
from experiments import default_scenarios,run_experiments
from charts import waiting_chart,occupancy_chart,comparison_chart
from exports import csv_bytes,run_zip,experiments_zip

st.set_page_config(page_title='Computer Lab Simulator',layout='wide')
st.title('Computer Lab Simulator')
st.caption('Explore how computer capacity and session limits affect student waiting.')
st.info('Sample inputs are synthetic teaching assumptions, not observations from a real laboratory.')
st.session_state.setdefault('scenarios',default_scenarios())
tabs = st.tabs(['Settings','Run simulation','Results','Compare scenarios'])
config = default_config()

with tabs[0]:
    st.subheader('Laboratory settings')
    cols = st.columns(3)
    config['computers'] = cols[0].number_input('Computers',1,200,20,key='computers')
    config['day_minutes'] = cols[1].number_input('Admissions open (minutes)',1.0,100000.0,480.0,step=30.0)
    limit = cols[2].number_input('Session limit (minutes, 0 = none)',0.0,100000.0,0.0,step=5.0)
    config['session_limit'] = limit or None
    first = st.selectbox('First student arrival',['After a sampled interval','At opening'])
    config['first_arrival'] = 'sampled' if first.startswith('After') else 'at_opening'
    st.caption('Starts empty. One FIFO queue. Identical computers. Admissions stop at the cutoff; all admitted students finish, including overtime.')
    for title,key,allow_zero in [('Time between arrivals','arrival_distribution',True),('Requested session length','session_distribution',False)]:
        st.subheader(title)
        table = st.data_editor(pd.DataFrame(config[key]),num_rows='dynamic',hide_index=True,
            key=key,column_config={'value':st.column_config.NumberColumn('Minutes',min_value=0.0,required=True),
                                 'probability':st.column_config.NumberColumn('Probability',min_value=0.0,max_value=1.0,format='%.4f',required=True)})
        config[key] = table.to_dict('records')
        errors = validate_distribution(config[key],title,allow_zero)
        if errors:
            for error in errors: st.error(error)
        else:
            with st.expander('Cumulative probabilities and random-digit ranges'):
                st.dataframe(pd.DataFrame(assignment_table(config[key])),hide_index=True)
    st.caption('Random digits use 0000–9999. Probabilities must total 1 and use at most four decimal places.')

with tabs[1]:
    st.subheader('Run a simulation')
    mode = st.radio('Random-number source',['Automatic','Manual'],horizontal=True)
    config['seed'] = st.number_input('Random seed',0,2**32-1,20261219,disabled=mode=='Manual')
    arrival_text,session_text = '', ''
    if mode=='Manual':
        config['student_limit'] = st.number_input('Maximum students',1,100000,5)
        st.caption('Enter whole numbers from 0 to 9999, separated by spaces or commas. The day cutoff still applies. At-opening mode does not consume a first arrival digit.')
        arrival_text = st.text_area('Arrival digits','1000 4000 7000 9500 1000')
        session_text = st.text_area('Session digits','1000 4000 7000 9500 1000')
    if st.button('Run simulation',type='primary'):
        try:
            errors = validate_config(config)
            if errors: raise ValueError('\n'.join(errors))
            digits = None
            if mode=='Manual':
                def parse(text):
                    return [int(x) for x in re.split(r'[\s,;]+',text.strip()) if x]
                digits = {'arrival':parse(arrival_text),'session':parse(session_text)}
            with st.spinner('Simulating the laboratory...'):
                st.session_state['last_run'] = run_simulation(config,digits)
                st.session_state['last_inputs'] = (deepcopy(config),mode,arrival_text,session_text)
            st.success('Simulation complete. Open Results for charts and performance measures.')
        except ValueError as exc:
            st.error(str(exc))
    run = st.session_state.get('last_run')
    if run:
        st.dataframe(pd.DataFrame(run['students']),hide_index=True)
        st.download_button('Download student table',csv_bytes(run['students']),'students.csv','text/csv')

# Warn in every tab when current inputs differ from the saved run.
run = st.session_state.get('last_run')
stale = run and st.session_state.get('last_inputs') != (config,mode,arrival_text,session_text)
if stale:
    st.warning('Inputs have changed. Tables, charts and exports still belong to the last successful run. Run the simulation again to update them.')

with tabs[2]:
    st.subheader('Run results')
    if not run:
        st.info('Run a simulation to see results here.')
    else:
        m = calculate_metrics(run)
        cols = st.columns(4)
        for col,label,value in zip(cols,['Students served','Mean wait','Students who waited','Opening-hours utilization'],
             [str(m['students_served']),f"{m['mean_wait']:.2f} min",f"{m['probability_wait']:.1%}",f"{m['utilization']:.1%}"]):
            col.metric(label,value)
        st.caption(f"Completed by closing: {m['completed_by_close']} · Overtime: {m['overtime']:.1f} min · Sessions limited: {m['limited_fraction']:.1%}")
        cols = st.columns(2)
        for col,maker in zip(cols,[waiting_chart,occupancy_chart]):
            fig=maker(run); col.pyplot(fig); plt.close(fig)
        with st.expander('All measures and per-computer utilization'):
            st.dataframe(pd.DataFrame([{'measure':k,'value':v} for k,v in m.items()]),hide_index=True)
            st.dataframe(pd.DataFrame(per_computer(run)),hide_index=True)
            st.caption('Waiting measures cover all admitted students, including overtime. Utilization and queue time averages cover opening hours only. Zero-duration event states do not contribute to maximum queue length.')
        with st.expander('Event log and saved settings'):
            st.json(run['config'])
            st.dataframe(pd.DataFrame(run['events']),hide_index=True)
        st.download_button('Download complete run (ZIP)',run_zip(run),'simulation_run.zip','application/zip')

with tabs[3]:
    st.subheader('Compare scenarios')
    st.caption('Four examples are ready. Save the current settings to add or replace a named scenario. Saved scenarios remain available during this browser session; download a configuration to keep them.')
    name = st.text_input('Scenario name','My scenario')
    if st.button('Save current settings as scenario'):
        candidate = {**deepcopy(config),'student_limit':None}
        errors = validate_config(candidate)
        if not name.strip(): st.error('Enter a scenario name.')
        elif errors: st.error('\n'.join(errors))
        else:
            st.session_state['scenarios'][name.strip()] = candidate
            st.success('Scenario saved.')
    scenarios = st.session_state['scenarios']
    st.dataframe(pd.DataFrame([{'Scenario':n,'Computers':c['computers'],'Admission window (min)':c['day_minutes'],
                              'Session cap (min)':str(c['session_limit']) if c['session_limit'] is not None else 'None'}
                             for n,c in scenarios.items()]),hide_index=True)
    selected = st.multiselect('Scenarios to compare',list(scenarios),default=list(scenarios)[:4])
    cols=st.columns(2)
    count = cols[0].number_input('Replications per scenario',2,100,30)
    base_seed=cols[1].number_input('First replication seed',0,2**32-101,1000)
    if st.button('Run comparison',type='primary'):
        try:
            chosen={k:deepcopy(scenarios[k]) for k in selected}
            seeds=list(range(base_seed,base_seed+count))
            with st.spinner('Running independent replications...'):
                detail,summary=run_experiments(chosen,seeds)
            st.session_state['comparison']=(detail,summary,chosen,seeds)
        except ValueError as exc: st.error(str(exc))
    if 'comparison' in st.session_state:
        detail,summary,chosen,seeds = st.session_state['comparison']
        if chosen != {k:scenarios[k] for k in selected} or seeds!=list(range(base_seed,base_seed+count)):
            st.warning('Comparison settings changed. The displayed comparison is from the previous successful run.')
        display = summary[['scenario','mean_wait_mean','mean_wait_std','utilization_mean','limited_fraction_mean']].copy()
        display['utilization_mean'] *= 100
        display['limited_fraction_mean'] *= 100
        display.columns=['Scenario','Mean wait (min)','Wait SD (min)','Utilization (%)','Sessions limited (%)']
        st.dataframe(display,hide_index=True,column_config={
            'Mean wait (min)':st.column_config.NumberColumn(format='%.3f'),
            'Wait SD (min)':st.column_config.NumberColumn(format='%.3f'),
            'Utilization (%)':st.column_config.NumberColumn(format='%.1f'),
            'Sessions limited (%)':st.column_config.NumberColumn(format='%.1f')})
        fig=comparison_chart(summary); st.pyplot(fig); plt.close(fig)
        st.caption('SD measures variation between days; it is not a confidence interval. Common seeds pair the same arrival and requested-session streams across alternatives.')
        with st.expander('Every replication'):
            st.dataframe(detail,hide_index=True)
        st.download_button('Download comparison (ZIP)',experiments_zip(detail,summary,chosen,seeds),'comparison.zip','application/zip')
    st.download_button('Download saved scenarios',json.dumps(scenarios,indent=2),'scenarios.json','application/json')
    uploaded=st.file_uploader('Restore scenarios from JSON',type='json')
    if uploaded and st.button('Import scenarios'):
        try:
            incoming=json.load(uploaded)
            if not isinstance(incoming,dict) or not incoming: raise ValueError('Provide a nonempty object of named scenarios.')
            for n,c in incoming.items():
                if not n.strip(): raise ValueError('Scenario names cannot be blank.')
                errors=validate_config(c)
                if errors: raise ValueError(n+': '+'; '.join(errors))
            st.session_state['scenarios']=incoming
            st.rerun()
        except (ValueError,TypeError) as exc: st.error(f'Could not import scenarios: {exc}')
