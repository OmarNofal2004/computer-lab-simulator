import io
import json
import random
import unittest
import zipfile
from copy import deepcopy
from config import default_config,validate_config
from probability import map_digit,assignment_table,validate_distribution,expected_value
from simulation import run_simulation
from metrics import calculate_metrics,per_computer


def manual_case():
    c=default_config()
    c.update(computers=2,day_minutes=10,student_limit=5,first_arrival='at_opening',
             arrival_distribution=[{'value':1,'probability':.5},{'value':2,'probability':.5}],
             session_distribution=[{'value':3,'probability':.5},{'value':5,'probability':.5}])
    return c,{'arrival':[0,0,0,5000],'session':[5000,0,0,5000,0]}


class ProbabilityTests(unittest.TestCase):
    def test_all_digits_exact_counts_and_boundaries(self):
        t=default_config()['arrival_distribution']
        counts={r['value']:0 for r in t}
        for d in range(10000): counts[map_digit(t,d)]+=1
        self.assertEqual(counts,{r['value']:round(r['probability']*10000) for r in t})
        self.assertEqual(map_digit(t,2999),1)
        self.assertEqual(map_digit(t,3000),2)
        for d in [-1,10000,1.2,True]:
            with self.assertRaises(ValueError): map_digit(t,d)

    def test_zero_probability_and_invalid_tables(self):
        t=[{'value':1,'probability':0},{'value':2,'probability':1}]
        self.assertEqual(map_digit(t,0),2)
        self.assertEqual(assignment_table(t)[0]['digit_range'],'No digits (p=0)')
        for t in [[],[{'value':-1,'probability':1}],[{'value':1,'probability':.9}],
                  [{'value':1,'probability':float('nan')}],
                  [{'value':1,'probability':.33333},{'value':2,'probability':.66667}],
                  [{'value':float('inf'),'probability':1}]]:
            self.assertTrue(validate_distribution(t,'test'))
        self.assertTrue(validate_distribution([{'value':0,'probability':1}],'arrivals',True))

    def test_generated_means_within_five_standard_errors(self):
        n=50000
        for name in ['arrival_distribution','session_distribution']:
            t=default_config()[name]
            rng=random.Random(173)
            sample=[map_digit(t,rng.randrange(10000)) for _ in range(n)]
            expected=expected_value(t)
            variance=sum(r['probability']*(r['value']-expected)**2 for r in t)
            self.assertLess(abs(sum(sample)/n-expected),5*(variance/n)**.5)


class SimulationTests(unittest.TestCase):
    def test_independent_hand_table(self):
        c,d=manual_case()
        run=run_simulation(c,d)
        actual=[tuple(r[k] for k in ['arrival','computer','start','end','wait']) for r in run['students']]
        # Calculated independently: PC2 releases at 4, PC1 at 5, then PC2 at 7.
        self.assertEqual(actual,[(0,1,0,5,0),(1,2,1,4,0),(2,2,4,7,2),(3,1,5,10,2),(5,2,7,10,2)])
        m=calculate_metrics(run)
        self.assertEqual(m['mean_wait'],1.2)
        self.assertEqual(m['max_wait'],2)
        self.assertEqual(m['probability_wait'],.6)
        self.assertEqual(m['mean_wait_if_waiting'],2)
        self.assertEqual(m['mean_time_in_system'],5)
        self.assertEqual(m['utilization'],.95)
        self.assertEqual(m['mean_queue'],.6)
        self.assertEqual(m['max_queue'],2)

    def test_one_computer(self):
        c,d=manual_case(); c['computers']=1
        run=run_simulation(c,d)
        self.assertEqual([r['start'] for r in run['students']],[0,5,8,11,16])
        self.assertEqual(calculate_metrics(run)['overtime'],9)

    def test_departure_at_arrival_time(self):
        c=default_config(); c.update(computers=1,day_minutes=7,
            arrival_distribution=[{'value':2,'probability':1}],
            session_distribution=[{'value':2,'probability':1}])
        run=run_simulation(c)
        self.assertEqual([r['wait'] for r in run['students']],[0,0,0])
        at4=[e['event'] for e in run['events'] if e['time']==4]
        self.assertEqual(at4,['departure','arrival','session_start'])

    def test_simultaneous_arrivals(self):
        c,d=manual_case(); c.update(computers=1,student_limit=3)
        c['arrival_distribution']=[{'value':0,'probability':.5},{'value':1,'probability':.5}]
        run=run_simulation(c,{'arrival':[0,0],'session':[0,0,0]})
        self.assertEqual([r['arrival'] for r in run['students']],[0,0,0])
        self.assertEqual([r['start'] for r in run['students']],[0,3,6])

    def test_empty_day_and_exact_cutoff(self):
        c=default_config(); c.update(day_minutes=1,arrival_distribution=[{'value':1,'probability':1}])
        run=run_simulation(c)
        self.assertEqual(run['students'],[])
        self.assertEqual(calculate_metrics(run)['utilization'],0)
        self.assertEqual(run['end_time'],1)

    def test_closing_drains_and_utilization_clips(self):
        c=default_config(); c.update(computers=1,day_minutes=2,first_arrival='at_opening',student_limit=1,
                                    session_distribution=[{'value':10,'probability':1}])
        m=calculate_metrics(run_simulation(c))
        self.assertEqual(m['utilization'],1)
        self.assertEqual(m['overtime'],8)
        self.assertEqual(m['completed_by_close'],0)
        self.assertEqual(m['students_served'],1)

    def test_cap_keeps_requested_and_actual_separate(self):
        c,d=manual_case(); c['session_limit']=2
        run=run_simulation(c,d)
        self.assertEqual([r['requested_duration'] for r in run['students']],[5,3,3,5,3])
        self.assertTrue(all(r['actual_duration']==2 for r in run['students']))
        self.assertEqual(calculate_metrics(run)['unmet_minutes'],9)

    def test_exhausted_manual_digits_abort(self):
        c,d=manual_case(); d['session']=[0]
        with self.assertRaisesRegex(ValueError,'session digits exhausted'): run_simulation(c,d)
        c,d=manual_case(); d['arrival']=[]
        with self.assertRaisesRegex(ValueError,'arrival digits exhausted'): run_simulation(c,d)

    def test_terminal_arrival_draw_is_recorded(self):
        c=default_config(); c.update(day_minutes=2,arrival_distribution=[{'value':1,'probability':1}])
        run=run_simulation(c,{'arrival':[0,9999],'session':[0]})
        self.assertEqual(len(run['students']),1)
        self.assertEqual(len(run['draw_log']),3)

    def test_reproducibility_and_immutable_config(self):
        c=default_config(); before=deepcopy(c)
        a=run_simulation(c); b=run_simulation(c)
        self.assertEqual(a,b)
        self.assertEqual(c,before)
        self.assertNotEqual(a['students'],run_simulation({**c,'seed':1})['students'])

    def test_many_runs_resource_and_conservation_invariants(self):
        for pcs in [1,5,20,30]:
            for seed in range(5):
                c=default_config(); c.update(computers=pcs,seed=seed)
                run=run_simulation(c)
                m=calculate_metrics(run)
                self.assertTrue(0<=m['utilization']<=1)
                self.assertTrue(all(e['busy']+e['available']==pcs and 0<=e['busy']<=pcs and e['waiting']>=0 for e in run['events']))
                self.assertEqual(run['events'][-1]['busy'],0)
                self.assertEqual(run['events'][-1]['waiting'],0)
                for pc in range(1,pcs+1):
                    rows=[r for r in run['students'] if r['computer']==pc]
                    self.assertTrue(all(a['end']<=b['start'] for a,b in zip(rows,rows[1:])))
                self.assertTrue(all(r['arrival']<=r['start']<r['end'] for r in run['students']))
                self.assertEqual(sorted(r['start'] for r in run['students']),[r['start'] for r in run['students']])
                pc_util=sum(r['utilization'] for r in per_computer(run))/pcs
                self.assertAlmostEqual(pc_util,m['utilization'])
                # Over the full drained horizon, integral of queue length equals total waiting time.
                area=sum((b['time']-a['time'])*a['waiting'] for a,b in zip(run['events'],run['events'][1:]))
                self.assertAlmostEqual(area,sum(r['wait'] for r in run['students']))

    def test_more_capacity_never_increases_wait_for_paired_inputs(self):
        c=default_config(); a=run_simulation(c); b=run_simulation({**c,'computers':30})
        self.assertEqual(a['draw_log'],b['draw_log'])
        self.assertTrue(all(y['wait']<=x['wait'] for x,y in zip(a['students'],b['students'])))

    def test_configuration_validation(self):
        for key,value in [('computers',0),('computers',1.5),('seed',-1),('day_minutes',float('nan')),
                          ('session_limit',0),('student_limit',0),('first_arrival','bad')]:
            c=default_config(); c[key]=value
            self.assertTrue(validate_config(c))
            with self.assertRaises(ValueError): run_simulation(c)


class ExportTests(unittest.TestCase):
    def test_complete_export_roundtrip(self):
        from exports import run_zip
        c,d=manual_case(); run=run_simulation(c,d)
        with zipfile.ZipFile(io.BytesIO(run_zip(run))) as z:
            saved=json.loads(z.read('run.json'))
            self.assertEqual(run_simulation(saved['config'],saved['manual_digits']),run)
            self.assertIn('events.csv',z.namelist())

    def test_experiments_repeat_and_export_config(self):
        from experiments import default_scenarios,run_experiments
        from exports import experiments_zip
        scenarios=default_scenarios(); seeds=[1,2]
        detail,summary=run_experiments(scenarios,seeds)
        self.assertEqual(len(detail),8)
        self.assertEqual(len(summary),4)
        self.assertTrue(detail.equals(run_experiments(scenarios,seeds)[0]))
        with zipfile.ZipFile(io.BytesIO(experiments_zip(detail,summary,scenarios,seeds))) as z:
            self.assertEqual(json.loads(z.read('experiment_config.json'))['seeds'],seeds)
        with self.assertRaises(ValueError): run_experiments(scenarios,[1,1])


if __name__=='__main__': unittest.main()
