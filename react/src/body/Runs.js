import React, { Component } from 'react';

import $ from 'jquery';

import {Fancy, Grid} from 'fancygrid-react';

class Runs extends React.Component {
  constructor(props) {
    super(props);
    this.state = {run: null, errors: [], now: Date.now(), monitorError: ''};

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
      return (
        <div className={`body-runs ${this.props.active? 'active' : ''}`}>
          <div className="screen-heading">
            <p className="screen-eyebrow">Overview</p>
            <h1>Scrape activity</h1>
            <p>Follow your runs, inspect page logs, and see what happens next.</p>
          </div>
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
			style={{
				'margin-top': '35px'
			}}
			filter={true}
			height={400}
			cellHeight={35}
			selModel={'row'}
			trackOver={true}
			id={'runs-grid-suppliers'}
            emptyText={'No runs to display. Start a scrape from Configuration.'}
			//flexScrollSensitive={false}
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
          <section className="run-monitor" aria-label="Selected run progress">
            {!run ? <p>Select a run above to see its progress and recent errors.</p> : <>
              <div className="run-monitor-heading">
                <h2>{run.supplier_name || run.website_name} · Run {run.run_id}</h2>
                <span>{run.finished ? 'Finished' : run.failure ? 'Needs attention' : 'Running'}</span>
              </div>
              <dl className="run-metrics">
                <div><dt>Elapsed</dt><dd>{progress.elapsed}</dd></div>
                <div><dt>Products collected</dt><dd>{run.products_collected == null ? '—' : run.products_collected.toLocaleString()}</dd></div>
                <div><dt>Pages processed</dt><dd>{progress.done.toLocaleString()}</dd></div>
                <div><dt>Pages remaining</dt><dd>{progress.remaining.toLocaleString()}</dd></div>
                <div><dt>Product pages remaining</dt><dd>{Number(run.products_to_do || 0).toLocaleString()}</dd></div>
              </dl>
              <progress value={progress.percent} max="100" aria-label="Discovered pages processed" />
              <p>{progress.done.toLocaleString()} of {progress.total.toLocaleString()} discovered pages processed · {progress.percent}%</p>
              <p className="run-monitor-note">The total can grow as more pages are discovered. Active run details refresh every 10 seconds.</p>
              {this.state.monitorError && <p role="status" className="preview-status-error">{this.state.monitorError}</p>}
              <h3>Recent page errors</h3>
              {!this.state.errors.length && <p>No page errors reported.</p>}
              {this.state.errors.map(error => <details className="run-error" key={error.url}>
                <summary>{error.url} · {error.failures} failed attempt{error.failures === 1 ? '' : 's'}</summary>
                <pre>{error.last_error}</pre>
              </details>)}
            </>}
          </section>
		  <Grid
			theme={'scrapper'}
			id={'grid-runs-log'}
			style={{
				'margin-top': '35px'
			}}
			title={'Log'}
			height={400}
			data={[]}
			events={this.getLinksEvents()}
			emptyText={'Select a run above to inspect its page logs.'}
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
		  <Grid
			theme={'scrapper'}
			id={'grid-runs-links'}
			style={{'margin-top': '35px'}}
			title={'Links'}
			height={400}
			data={[]}
			events={this.getLinksEvents()}
			emptyText={'Select a run above to inspect discovered links.'}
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
        this.setState({run: response.data.run[0] || null, errors: response.data.errors,
          now: Date.now(), monitorError: ''});
      },
      error: () => {
        if (this.state.run && this.state.run.run_id === run.run_id)
          this.setState({monitorError: 'Could not refresh run details. Showing the last available data.'});
      },
      complete: () => { this.monitorPending = false; }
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
      width: 65,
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
		me.monitorTimer = setInterval(function(){
		  var switcherButton = Fancy.getWidget('run-button-active');
		  
		  if(!Fancy.select('.body-runs.active').length){
			return;
		  }
		  me.refreshMonitor();
		  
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
	this.setState({run: {...dataItem.get()}, errors: [], now: Date.now(), monitorError: ''}, () => this.refreshMonitor(true));
	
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
		me.setState({run: null, errors: [], monitorError: ''});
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
