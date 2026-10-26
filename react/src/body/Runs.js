import React, { Component } from 'react';

import $ from 'jquery';

import {Fancy, Grid} from 'fancygrid-react';

class Runs extends React.Component {
  constructor(props) {
    super(props);
    this.state = {run: null, errors: [], activity: [], rawLogs: [], rawLogError: '', now: Date.now(), monitorError: '', logCount: 0};

    Fancy.defineControl('runs-active', {
	  controls: [{
		event: 'cellclick',
		selector: '.action-column-cancel',
		handler: 'onClickLink'
	  }],
	  onClickLink: function(grid, o){
		o.e.preventDefault();
		var item = o.item;

		grid.showLoadMask('Canceling Supplier');

		$.ajax({
		  url: '/api/v1/runs/' + item.get('run_id'),
		  type: 'POST',
		  dataType: 'json',
		  data: JSON.stringify({
			cancel: true
		  }),
		  success: function(response){
			grid.hideLoadMask();
			setTimeout(function(){
			  grid.load();
			}, 100);
		  }
		});
	  }
	});

  }

  render() {
      const run = this.state.run;
      const progress = run && this.getRunProgress(run, this.state.now);
      const name = run && (run.supplier_name || run.website_name);
      const status = run && (run.finished ? 'Finished' : run.failure ? 'Needs attention' : 'Running');
      const idle = run && (run.finished || run.failure);
      return (
        <div className={`body-runs ${this.props.active? 'active' : ''}`}>
          <div className="page-head">
            <div>
              <div className="eyebrow">Live operations</div>
              <h1>Scrape activity</h1>
              <p>Follow the run, then inspect the pages behind the numbers.</p>
            </div>
            {run && <span className={`pill ${idle ? 'is-idle' : ''}`}>{status}</span>}
          </div>
          {run && <div className="run-strip"><span className="selected">SELECTED RUN</span><strong>{name}</strong><span className="sub">Run #{run.run_id}</span><small>Started {String(run.started).slice(0, 16).replace('T', ' ')}</small></div>}
          {run && <section className={`run-monitor ${idle ? '' : 'is-running'}`} aria-label="Selected run progress">
            <div className="b-title">
              <div className="run-orbit" role="img" aria-label={`${progress.percent}% of discovered pages processed`}>
                <svg viewBox="0 0 220 220" aria-hidden="true">
                  <circle className="run-orbit-track" cx="110" cy="110" r="83" pathLength="100" />
                  <circle className="run-orbit-progress" cx="110" cy="110" r="83" pathLength="100" strokeDasharray={`${progress.percent} 100`} />
                  <g className="run-orbit-scan"><circle cx="110" cy="16" r="5" /><circle cx="110" cy="16" r="11" opacity=".18" /></g>
                </svg>
                <div className="run-orbit-center"><strong>{progress.percent}%</strong><small>OF DISCOVERED<br/>PAGES</small></div>
              </div>
              <div>
                <div className="card-label">Run progress / {progress.done.toLocaleString()} of {progress.total.toLocaleString()} pages</div>
                <h2>{name}</h2>
                <div className="sub">{run.finished ? 'Run finished' : `Scanning discovered pages · ${progress.remaining.toLocaleString()} still queued`}</div>
              </div>
            </div>
            <div className="metrics">
              <div className="metric"><strong>{run.products_collected == null ? '—' : run.products_collected.toLocaleString()}</strong><small>Products</small></div>
              <div className="metric"><strong>{progress.remaining.toLocaleString()}</strong><small>Queued</small></div>
              <div className="metric"><strong>{progress.elapsed}</strong><small>Elapsed</small></div>
            </div>
          </section>}
          <div className="run-workspace" style={run ? undefined : {display: 'none'}}>
            <aside className="run-activity-panel surface" aria-label="Run activity">
            <div className="section-head"><h3>Live activity</h3><span className="count">LATEST {Math.min(6, this.state.activity.length)}</span></div>
            <div className="run-current"><span className="card-label">Current page</span><code>{this.state.activity[0] ? this.state.activity[0].url : 'Waiting for page activity…'}</code></div>
            <div className="run-activity">
              {!this.state.activity.length && <p>No page activity reported yet.</p>}
              {this.state.activity.slice(0, 6).map((item, index) => <div className="run-activity-row" key={`${item.datetime}-${item.url}-${index}`}>
                <time>{String(item.datetime).slice(11, 19)}</time><span>{item.result || (item.answer_code ? `HTTP ${item.answer_code}` : 'Page processed')} · {item.url}</span>
              </div>)}
            </div>
            {this.state.monitorError && <p role="status" className="run-monitor-warning">{this.state.monitorError}</p>}
            </aside>
          {/* Keep both grids mounted for Fancy widget lookup and live updates. */}
          <div className="run-tables surface data-panel">
          <section className="run-table-panel run-discovered-links">
            <div className="section-head"><h3>Links</h3><span className="count">{progress ? `${progress.total.toLocaleString()} DISCOVERED · ${progress.done.toLocaleString()} DONE` : ''}</span></div>
			<Grid
			theme={'scrapper'}
			id={'grid-runs-links'}
			height={230}
			data={[]}
			events={this.getLinksEvents()}
			emptyText={'Select a run below to inspect discovered links.'}
			defaults={{
			  sortable: true,
			  draggable: true,
			  resizable: true
			}}
			selModel={'cells'}
			cellTrackOver={true}
			flexScrollSensitive={false}
			columns={this.getLinksColumns()}>
		  </Grid>
          </section>
          <section className="run-table-panel run-page-logs">
            <div className="section-head"><h3>Logs</h3><span className="count">{this.state.logCount} ENTRIES</span></div>
		  <Grid
			theme={'scrapper'}
			id={'grid-runs-log'}
			height={220}
			data={[]}
			events={this.getLinksEvents()}
			emptyText={'Select a run below to inspect its page logs.'}
			defaults={{
			  sortable: true,
			  draggable: true,
			  resizable: true
			}}
			selModel={'cells'}
			cellTrackOver={true}
			flexScrollSensitive={false}
			columns={this.getLogColumns()}
			>
		  </Grid>
          </section>
          </div>
		  </div>
          {run && <section className="surface run-diagnostics-panel" aria-label="Run diagnostics">
            <div className="section-head"><h3>Diagnostics</h3><span className="count">RAW OUTPUT AND FAILED PAGES</span></div>
            <div className="run-diagnostics">
              <details ref={node => { this.rawLogsDetails = node; }} onToggle={event => { if (event.target.open) this.refreshRawLogs(); }}><summary>Raw terminal logs</summary>
                {this.state.rawLogError && <p role="status" className="run-monitor-warning">{this.state.rawLogError}</p>}
                <pre>{this.state.rawLogs.length ? this.state.rawLogs.join('\n') : 'No terminal logs captured yet.'}</pre>
              </details>
              <details ref={node => { this.pageErrorsDetails = node; }}><summary>Page errors{this.state.errors.length ? ` (${this.state.errors.length})` : ''}</summary>
                {!this.state.errors.length && <p>No page errors reported.</p>}
                {this.state.errors.map(error => <details className="run-error" key={error.url}>
                  <summary>{error.url} · {error.failures} failed attempt{error.failures === 1 ? '' : 's'}</summary>
                  <pre>{error.last_error}</pre>
                </details>)}
              </details>
            </div>
          </section>}
          <section className="surface runs-picker">
            <div className="section-head"><h3>All runs</h3><span className="count">SELECT ONE TO FOLLOW IT</span></div>
		  <Grid
			tbar={[{
			  style: {
				'margin-right': '0px'
			  },
			  type: 'switcher',
			  id: 'run-button-active',
			  value: true,
			  events: [{
				change: this.onActiveChange
			  }]
			},{
			  type: 'text',
			  text: 'Active only'
			}]}
			theme={'scrapper'}
			style={{'margin-top': '12px'}}
			filter={true}
			height={300}
			cellHeight={35}
			selModel={'row'}
			trackOver={true}
			id={'runs-grid-suppliers'}
            emptyText={'No runs to display. Start a scrape from Configuration.'}
			defaults={{
			  sortable: true,
			  draggable: true,
			  resizable: true,
			  menu: true
			}}
			data={{
			  proxy: {
				url: '/api/v1/runs',
				params: {
				  status: 'active'
				}
			  }
			}}
			columns={this.getSitesColumns()}
			events={this.getSitesEvents()}
			controllers={['runs-active']}
			>
		  </Grid>
          </section>
		</div>
      );
  }

  componentWillUnmount() {
    clearInterval(this.monitorTimer);
  }

  getRunProgress(run, now) {
    const done = Number(run.links_done || 0);
    const remaining = Number(run.links_to_do || 0);
    const total = done + remaining;
    const seconds = Math.max(0, Math.floor(((run.finished ? Date.parse(run.finished) : now) - Date.parse(run.started)) / 1000)) || 0;
    return {done, remaining, total, percent: total ? Math.round(done / total * 100) : 0,
      elapsed: Math.floor(seconds / 60) + 'm ' + seconds % 60 + 's'};
  }

  refreshMonitor(force = false) {
    const run = this.state.run;
    if (!run || (!force && run.finished) || this.monitorPending) return;
    this.monitorPending = true;
    this.setState({now: Date.now()});
    $.ajax({url: '/api/v1/runs/' + run.run_id + '?summary=1',
      success: response => {
        if (!this.state.run || this.state.run.run_id !== run.run_id) return;
        this.setState({run: response.data.run[0] || null, errors: response.data.errors || [],
          activity: response.data.activity || [],
          now: Date.now(), monitorError: ''});
      },
      error: () => {
        if (this.state.run && this.state.run.run_id === run.run_id)
          this.setState({monitorError: 'Could not refresh run details. Showing the last available data.'});
      },
      complete: () => { this.monitorPending = false; }
    });
  }

  refreshRawLogs() {
    $.ajax({url: '/api/v1/terminal-logs/',
      success: response => this.setState({rawLogs: response.data || [], rawLogError: ''}),
      error: () => this.setState({rawLogError: 'Could not load terminal logs.'})
    });
  }

  getLogColumns() {
	return [{
	  index: 'id',
	  hidden: true
	},{
	  title: 'Timestamp',
	  index: 'datetime',
	  type: 'date',
	  format: {
		read: 'Y-m-d G:i:s',
		write: 'Y-m-d G:i'
	  },
	  width: 110
	},{
	  title: 'Url',
	  index: 'url',
	  flex: 1
	},{
	  title: 'Answer code',
	  index: 'answer_code'
	},{
	  title: 'Result',
	  index: 'result',
	  cellTip: true
    }]
  }
  
  getLinksColumns() {
	return [{
	  index: 'id',
	  hidden: true
	},{
	  title: 'Url',
	  index: 'url',
	  flex: 1
	},{
	  title: 'Url type',
	  index: 'url_type'
	},{
	  title: 'Status',
	  width: 100,
	  render: function(o){
		o.value = o.data.failures ? 'Failed' : o.data.retrieved ? 'Processed' : 'Queued';
		return o;
	  }
	},{
	  title: 'Retrieved',
	  index: 'retrieved',
	  type: 'date',
	  format: {
		read: 'Y-m-d G:i:s',
	    write: 'Y-m-d G:i'
	  }
	},{
	  title: 'Failures',
	  type: 'number',
	  index: 'failures'
	},{
	  title: 'Last error',	  
	  index: 'last_error',
	  cellTip: function(o){
		if(o.value === null){
		  return false;
		}
		  
		return o.value.replace(/\n/g, '<br>');
	  }
    }]  
  }
  
  getSitesColumns() {
	return [{
	  type: 'select',
	  locked: true
	},{
	  title: 'Supplier',
	  width: 200,
	  index: 'supplier_name'
	},{
	  title: 'Site',
	  index: 'website_url'
	},{
	  title: 'Started',
	  type: 'date',
	  width: 110,
	  format: {
	    read: 'Y-m-d G:i:s',
		write: 'Y-m-d G:i'
	  },
	  index: 'started'
	},{
	  title: 'Finished',
	  type: 'date',
	  width: 110,
	  format: {
	    read: 'Y-m-d G:i:s',
		write: 'Y-m-d G:i'
	  },
	  index: 'finished'
	},{
	  title: 'Links TODO',
	  index: 'links_to_do'
	},{
	  title: 'Links DONE',
	  index: 'links_done'
	},{
	  title: 'Products TODO',
	  width: 120,
	  index: 'products_to_do'
	},{
	  title: 'Products DONE',
	  width: 120,
	  index: 'products_done'
	},{
	  title: 'Failure',
	  type: 'text',
	  cellTip: function(o){
		if(o.value === null){
		  return false;
		}
		  
		return o.value.replace(/\n/g, '<br>');
	  },
	  cls: 'column-failure',
	  index: 'failure'
	},{
      width: 90,
	  rightLocked: true,
	  cls: '',
	  ellipsis: false,
	  render: function(o){
		o.value = '<div class="action-column-cancel">Cancel</div>';
		
		if(o.data.finished){
		  o.value = '';
		}
		  
		return o;
	  }
    }]  
  }
  
  getSitesEvents() {
	var me = this;
	  
	return [{
	  init: function(grid){
		grid.on('load', function(){
		  if(me.state.run || !grid.getTotal()) return;
		  setTimeout(function(){ if(!me.state.run) grid.selectRow(0, true); }, 50);
		});
		me.monitorTimer = setInterval(function(){
		  var switcherButton = Fancy.getWidget('run-button-active');
		  
		  if(!Fancy.select('.body-runs.active').length){
			return;
		  }
		  me.refreshMonitor();
		  if(me.rawLogsDetails && me.rawLogsDetails.open) me.refreshRawLogs();
		  
		  if( switcherButton.get() ){
			if(grid.logs_last_update && grid.links_last_update){
			  var logsDate = Fancy.Date.format(grid.logs_last_update, 'Y-m-dTG:i:s');
			  var linksDate = Fancy.Date.format(grid.links_last_update, 'Y-m-dTG:i:s');
			  var logsGrid = Fancy.getWidget('grid-runs-log');
			  
			  logsGrid.clearDirty();
			  
			  $.ajax({
				  url: '/api/v1/logs/' + grid.runId + '/',
				  data: {
					fromts: logsDate
				  },
				  success: function(response){
					var changes = {};
					
					//datetime, datetime, answer_code, result
	  
					if(response.data.length){
					  var item0 = response.data[0];
					  
					  grid.logs_last_update = Fancy.Date.parse(item0.datetime, 'Y-m-d G:i:s');
					}
					
					Fancy.each(response.data, function(item){
					  var _item = logsGrid.findItem('id', item.id)[0];
					  
					  if(!_item){
						logsGrid.insert(0, item);
						return;
					  }
					  
					  var id = _item.get('id');
					  
					  if(!_item){
					    Fancy.each(item, function(value, key){
						  if(value !== _item.get(key)){
							changes[id] = changes[id] || {};
							changes[id][key] = value;
							
							logsGrid.setById(id, key, value);
						  }
						});
					  }
					});
					
					logsGrid.update();
					me.setState({logCount: logsGrid.getTotal()});
					
					setTimeout(function(){
					  logsGrid.hideLoadMask();
					}, 300);
				  }
				});
				
				var linksGrid = Fancy.getWidget('grid-runs-links');
				linksGrid.clearDirty();
				
				$.ajax({
				  url: '/api/v1/links/' + grid.runId + '/',
				  data: {
					fromts: logsDate
				  },
				  success: function(response){
					var changes = {};
					
					if(response.data.length){
					  var item0 = response.data[0];
					  
					  grid.links_last_update = Fancy.Date.parse(item0.last_update, 'Y-m-d G:i:s');
					  
					  Fancy.each(response.data, function(item){
					    var oldItem = linksGrid.findItem('id', item.id)[0];
						
						if(!oldItem){
						  linksGrid.insert(0, item);
						}
						else{
						  var id = oldItem.get('id');
							
						  Fancy.each(['url_type', 'retrieved', 'failures', 'last_error'], function(p){
							var oldValue = oldItem.get(p),
							  newValue = item[p];
							  
						    if(item[p] !== oldValue){
						      changes[id] = changes[id] || {};
							
							  changes[id][p] = newValue;
							  linksGrid.setById(id, p, newValue);
						    }
						  });
						}
					  });
					}
					
					linksGrid.update();
					
					setTimeout(function(){
					  linksGrid.hideLoadMask();
					  
					  Fancy.each(changes, function(_changes, id){
					    var rowIndex = linksGrid.getRowById(id);
						  
						Fancy.each(_changes, function(value, p){
						  var columnIndex = linksGrid.getColumnOrderByKey(p).order;						  
						  
						  linksGrid.flashCell(rowIndex, columnIndex);
						});
						
					  });
					}, 300);
				  }
				});
			}
			
			$.ajax({
			  url: '/api/v1/runs',
			  data: {
			    status: 'active'
			  },
			  success: function(response){
				var sitesGrid = Fancy.getWidget('runs-grid-suppliers'),
				  oldData = sitesGrid.getData(),
				  changes = {},
				  data = response.data;
				
				sitesGrid.clearDirty();
				
				Fancy.each(data, function(item){
				  var run_id = item.run_id,
				    oldItem = sitesGrid.findItem('run_id', run_id)[0],
					id;
				  
				  if(!oldItem){
					sitesGrid.insert(0, item);
					return;
				  }
				  
				  id = oldItem.get('id');
				  
				  Fancy.each(item, function(value, key){
					var oldValue = oldItem.get(key);
					
					if(oldValue !== value){
					  changes[id] = changes[id] || {};
					  changes[id][key] = value;
					}
				  });
				});
				
				Fancy.each(changes, function(itemChanges, id){
				  var rowIndex = sitesGrid.getRowById(id);
				  
				  Fancy.each(itemChanges, function(value, key){
					var columnOrder = sitesGrid.getColumnOrderByKey(key).order;
					
					sitesGrid.setById(id, key, value);
					sitesGrid.flashCell(rowIndex, columnOrder);					
				  });
				});
				
				//sitesGrid.setData(response.data);
				sitesGrid.update();
			  }
			});
		  }
		}, 10000);
	  }
	},{
	  selectrow: (...args) => this.onSelectRow(...args)
	},{
	  clearselect: () => this.onClearSelect()
	}]
  }

  getLinksEvents() {
	var me = this;

	return [{
	        cellclick: function(grid, o){
                    var text = $(o.cell).text()
                    const el = document.createElement('textarea');
                    el.value = text;
                    document.body.appendChild(el);
                    el.select();
                    document.execCommand('copy');
                    document.body.removeChild(el);
                }
            }]
  }
  
  onSelectRow(grid, rowIndex, dataItem) {
	var me = this,
	  sitesGrid = Fancy.getWidget('runs-grid-suppliers'),
	  logsGrid = Fancy.getWidget('grid-runs-log'),
	  linksGrid = Fancy.getWidget('grid-runs-links');
	
	//temp bug fix
	if(dataItem === undefined){
		return;
	}
	this.setState({run: {...dataItem.get()}, errors: [], activity: [], now: Date.now(), monitorError: ''}, () => {
	  // The log and links grids were hidden, so let Fancy re-measure them now they are visible.
	  window.dispatchEvent(new Event('resize'));
	  this.refreshMonitor(true);
	});
	
	logsGrid.showLoadMask();
	linksGrid.showLoadMask();
	
	grid.runId = dataItem.get('run_id');
	
	$.ajax({
	  url: '/api/v1/logs/' + dataItem.get('run_id'),
	  success: function(response){
		if(response.data.length){
		  var item0 = response.data[0];
		  
		  grid.logs_last_update = Fancy.Date.parse(item0.datetime, 'Y-m-d G:i:s');
		}
		  
		logsGrid.setData(response.data);
		logsGrid.update();
		me.setState({logCount: response.data.length});
		
		setTimeout(function(){
		  logsGrid.hideLoadMask();
		}, 300);
	  }
	});
	
	$.ajax({
	  url: '/api/v1/links/' + dataItem.get('run_id'),
	  success: function(response){
		if(response.data.length){
		  var item0 = response.data[0];
		  
		  grid.links_last_update = Fancy.Date.parse(item0.last_update, 'Y-m-d G:i:s');
		}
		
		linksGrid.setData(response.data);
		linksGrid.update();
		
		setTimeout(function(){
		  linksGrid.hideLoadMask();
		}, 300);
	  }
	});
  }
  
  onClearSelect() {
	const me = this;
	var sitesGrid = Fancy.getWidget('runs-grid-suppliers'),
	  logsGrid = Fancy.getWidget('grid-runs-log'),
	  linksGrid = Fancy.getWidget('grid-runs-links');
	  
	setTimeout(function(){
	  if(sitesGrid.getSelection().length === 0){
		me.setState({run: null, errors: [], activity: [], monitorError: '', logCount: 0});
		logsGrid.setData([]);
		logsGrid.update();
	    linksGrid.setData([]);
	    linksGrid.update();
	  }
	}, 30);
  }
  
  onActiveChange(switcher, value) {
	var grid = Fancy.getWidget('runs-grid-suppliers'),
	  status = value === true? 'active' : 'finished';
	
	grid.setParams({
      status: status
    });
	
    grid.load();
  }
  
  onCancelClick(button, e) {
	var grid = Fancy.getWidget('runs-grid-suppliers'),
	  item = e.item;
	  
	grid.showLoadMask('Canceling Supplier');
		
	$.ajax({
	  url: '/api/v1/runs/' + item.get('run_id'),
	  type: 'POST',
      dataType: 'json',
	  data: JSON.stringify({
		cancel: true
	  }),
	  success: function(response){
		grid.hideLoadMask();
		setTimeout(function(){
		  grid.load();
		}, 100);
	  }
	});
  }
  

}

export default Runs;
