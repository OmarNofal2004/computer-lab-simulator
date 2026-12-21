import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

TEAL = '#0F766E'


def waiting_chart(run):
    fig,ax = plt.subplots(figsize=(7,3.7),layout='constrained')
    waits = [s['wait'] for s in run['students']]
    if waits:
        ax.hist(waits,bins=min(20,max(1,len(set(waits)))),color=TEAL,edgecolor='white')
    else:
        ax.text(.5,.5,'No students admitted',ha='center',transform=ax.transAxes)
    ax.set(xlabel='Waiting time (minutes)',ylabel='Students',title='Student waiting times')
    return fig


def occupancy_chart(run):
    fig,ax = plt.subplots(figsize=(7,3.7),layout='constrained')
    # The final state at each timestamp is the state held until the next event.
    states = {e['time']:e for e in run['events']}
    xs = list(states)
    ax.step(xs,[states[t]['busy'] for t in xs],where='post',color=TEAL,label='Busy computers')
    ax.axvline(run['config']['day_minutes'],color='#B45309',ls='--',label='Admissions close')
    ax.set(xlabel='Minutes since opening',ylabel='Computers in use',title='Computer occupancy',
           ylim=(0,run['config']['computers']+1))
    ax.legend(fontsize=8)
    return fig


def comparison_chart(summary):
    fig,ax = plt.subplots(figsize=(8,4),layout='constrained')
    ax.barh(summary['scenario'],summary['mean_wait_mean'],
            xerr=summary['mean_wait_std'].fillna(0),color=TEAL,capsize=4)
    ax.set(xlabel='Mean waiting time (minutes)',title='Scenario comparison (error bars: replication SD)')
    ax.invert_yaxis()
    return fig
