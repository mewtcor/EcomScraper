import React, { Component } from 'react';

import $ from 'jquery';

import {Fancy, Grid, Form} from 'fancygrid-react';
import {readWorkspace, saveWorkspace, restoreSelection} from '../workspace';
import {PICKER_FIELDS, pickerDocument, xpathForElement, insertPickerXpath} from './selectorPicker';

const CONFIG_TEMPLATE_LINKS = JSON.stringify({
  products: {xpaths: [''], regexps: ['']},
  categories: {xpaths: [], regexps: []}
}, null, 2);

const CONFIG_TEMPLATE_PRODUCTS = JSON.stringify({
  variant_settings: {rules: '', xpath: '', product_code: ''},
  product_selectors: {
    name: {rules: '', xpath: '', kwargs: {}},
    category1: {rules: '', xpath: '', kwargs: {}},
    category2: {rules: '', xpath: '', kwargs: {}},
    category3: {rules: '', xpath: '', kwargs: {}},
    description: {rules: 'noHtml noNewLines strip', xpath: '', kwargs: {}},
    image_file_name_1: {rules: 'strip', xpath: '', kwargs: {}}
  },
  additional_selectors: {
    price: {index: 0, rules: '', xpath: ''},
    availability: {index: 0, rules: '', xpath: ''}
  }
}, null, 2);

const isBlankConfig = (config) => !config || Object.keys(config).length === 0;

class Configuration extends React.Component {
  constructor(props) {
    super(props);
	const savedPreviewTab = readWorkspace('previewTab', 'products');
	this.state = {previewTab: ['products', 'variants', 'links'].includes(savedPreviewTab) ? savedPreviewTab : 'products', previewCounts: {products: 0, variants: 0, links: 0},
	  previewStatus: 'Process a URL to preview the results.', previewError: '', pickerField: 'name', pickerStatus: '', pickerSnapshot: null,
	  pickerXpath: '', pickerResult: null, pickerBusy: false};
	this.pickerRequestId = 0;
	
	//this.loadDataInCombos();
	
	this.sitesMap = {};
	this.activeSite;
	
	this.ons();
	this.initController();
  }

  render() {
	  var me = this;
	  
      return (
        <div className="body-configuration">
          <div className="screen-heading">
            <p className="screen-eyebrow">Workspace</p>
            <h1>Configure your scrape</h1>
            <p>Choose a website, define what to collect, and preview your results.</p>
          </div>
		  <Form
		    style={{
			  'float': 'left'
			}}
		    id={'configuration-form-1'}
			theme={'scrapper'}
		    //title={'Form'}
		    height={150}
			events={[{
			  init: function(){
				me.loadDataInCombos();
				this.hideBar('buttons');
			  }
			}]}
			items={this.getFormItems()}
			bbar={this.getFormBBar()}
			buttons={this.getFormButtons()}>
		  </Form>
		  <details className="configuration-settings" onToggle={event => {
            if (event.currentTarget.open) Fancy.getWidget('configuration-form-3').onWindowResize();
          }}>
            <summary>Scrape settings <span>Initial URL, dynamic loading, and selectors</span></summary>
		  <Form
		    id={'configuration-form-3'}
			theme={'scrapper'}
		    height={450}
			items={this.getFormItems3()}
			tbar={[{
			  type: 'text',
			  text: 'Initial Url: ',
			  style: {
				'margin-left': '5px'
			  }
			},{
			  type: 'string',
			  width: 300,
			  disabled: true,
			  id: 'configuration-initial-url-field'
			},'side',{
			  type: 'text',
			  text: 'Dynamic: '
			},{
			  type: 'switcher',
			  id: 'run-button-dynamic',
			  disabled: true,
			  value: false
			}]}			
			bbar={[{
			  text: ' Save ',
			  id: 'configuration-save-config-button',
			  disabled: true,
			  handler: function(){
			      var fieldInitialUrl = Fancy.getWidget('configuration-initial-url-field'),
					fieldLinks = Fancy.getWidget('configuration-links-textarea'),
					fieldProducts = Fancy.getWidget('configuration-products-textarea'),
					fieldError = Fancy.getWidget('configuration-error-text'),
					dynamicSwitcher = Fancy.getWidget('run-button-dynamic');
				  
				  $.ajax({
					url: '/api/v1/config/' + me.activeSite,
					type: 'POST',
					dataType: 'json',
					data: JSON.stringify({
					  initial_url: fieldInitialUrl.get(),
					  config_links: JSON.stringify(fieldLinks.get()),
					  config_products: JSON.stringify(fieldProducts.get()),
					  dynamic_content: dynamicSwitcher.get()
					}),
					success: function(response){
					  fieldProducts.clearValid();
					  fieldLinks.clearValid();
					  fieldError.hide();
					},
					error: function(response){
					  fieldProducts.failedValid();
					  fieldLinks.failedValid();
					  
					  fieldError.show();
					  fieldError.el.dom.innerHTML = JSON.parse(response.responseText).error;
					}
				  });
			  }
			},{
			  type: 'text',
			  cls: 'error-text-field-cls',
			  id: 'configuration-error-text',
			  hidden: true,
			  text: 'Error'
			}]}>
		  </Form>
          </details>
		  <Form
		    title={'Try Config'}
		    style={{
			  position: 'relative',
			  top: '30px'
			}}
		    id={'configuration-form-2'}
			theme={'scrapper'}
		    //title={'Form'}
		    height={120}
			items={this.getFormItems2()}>
		  </Form>
		  <details className="website-preview">
            <summary>Website preview <span>Expand to view the page being processed</span></summary>
            <iframe id="iframe" title="Website preview" src="" height="500px" />
          </details>
		  <details className="selector-picker">
            <summary>Pick an XPath <span>Click a value on a page and review the matches</span></summary>
            <div className="selector-picker-controls">
              <label>Field <select value={this.state.pickerField} onChange={event => {
                if (this.state.pickerSnapshot) this.pickerRequestId += 1;
                this.setState({pickerField: event.target.value, pickerXpath: '', pickerResult: null,
                  pickerBusy: this.state.pickerSnapshot ? false : this.state.pickerBusy,
                  pickerStatus: 'Click the value you want on the page.'});
              }}>
                {PICKER_FIELDS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select></label>
              <button type="button" disabled={!this.activeSite || this.state.pickerBusy} onClick={() => this.loadPickerPage()}>
                Load current URL
              </button>
            </div>
            {this.state.pickerSnapshot && <>
              <p>Click a value in this snapshot. Supplier scripts are disabled.</p>
              <iframe ref={frame => { this.pickerFrame = frame; }} title="Click to select a value"
                sandbox="allow-same-origin" srcDoc={this.state.pickerSnapshot.previewHtml}
                onLoad={() => this.bindPickerFrame()} />
              <label>Candidate XPath <input value={this.state.pickerXpath} onChange={event => {
                this.pickerRequestId += 1;
                this.setState({pickerXpath: event.target.value, pickerResult: null, pickerBusy: false,
                  pickerStatus: 'Check matches to review this XPath.'});
              }} /></label>
              <button type="button" disabled={!this.state.pickerXpath || this.state.pickerBusy} onClick={() => this.validatePickerXpath()}>
                Check matches
              </button>
              {this.state.pickerResult && <div className="selector-picker-matches">
                <strong>{this.state.pickerResult.count} match{this.state.pickerResult.count === 1 ? '' : 'es'}</strong>
                <ol>{this.state.pickerResult.samples.map((sample, index) => <li key={index}>{sample}</li>)}</ol>
                <button type="button" disabled={!this.state.pickerResult.count} onClick={() => this.usePickerXpath()}>
                  Use XPath in config
                </button>
              </div>}
            </>}
            <p role="status" aria-live="polite">{this.state.pickerStatus}</p>
          </details>
		  
		  <section className="preview-results" aria-label="Preview results">
            <p className={'preview-status' + (this.state.previewError ? ' preview-status-error' : '')}
              role="status" aria-live="polite">{this.state.previewStatus}</p>
            {this.state.previewError && <div className="preview-error">
              <button type="button" className="preview-retry" onClick={() => this.onProcessClick(null, this.previewRequestData)}>
                Retry preview
              </button>
              <details>
              <summary>Technical error details</summary><pre>{this.state.previewError}</pre>
              </details>
            </div>}
            <div className="preview-tabs" role="tablist" aria-label="Preview results">
              {['products', 'variants', 'links'].map(tab => <button key={tab} type="button"
                role="tab" id={'preview-tab-' + tab} aria-controls={'preview-panel-' + tab}
                aria-selected={this.state.previewTab === tab}
                tabIndex={this.state.previewTab === tab ? 0 : -1}
                onClick={() => this.selectPreviewTab(tab)}
                onKeyDown={event => {
                  const tabs = ['products', 'variants', 'links'];
                  let index = tabs.indexOf(tab);
                  if (event.key === 'ArrowRight') index = (index + 1) % tabs.length;
                  else if (event.key === 'ArrowLeft') index = (index + tabs.length - 1) % tabs.length;
                  else if (event.key === 'Home') index = 0;
                  else if (event.key === 'End') index = tabs.length - 1;
                  else return;
                  event.preventDefault();
                  this.selectPreviewTab(tabs[index], true);
                }}>
                {tab[0].toUpperCase() + tab.slice(1)} <span>{this.state.previewCounts[tab].toLocaleString()}</span>
              </button>)}
            </div>
            <div id="preview-panel-links" role="tabpanel" aria-labelledby="preview-tab-links"
              aria-hidden={this.state.previewTab !== 'links'}
              className={'preview-panel' + (this.state.previewTab === 'links' ? ' is-active' : '')}>
		  <Grid
		    id={'configuration-links'}
			title={'Links'}
			theme={'scrapper'}
			height={400}
			data={[]}
			flexScrollSensitive={false}
			defaults={{
			  sortable: true,
			  draggable: true,
			  resizable: true
			}}
			selModel={'cells'}
			cellTrackOver={true}
			controllers={['configuration-links']}
			columns={this.getLinksColumns()}>
		  </Grid>
            </div>
            <div id="preview-panel-products" role="tabpanel" aria-labelledby="preview-tab-products"
              aria-hidden={this.state.previewTab !== 'products'}
              className={'preview-panel' + (this.state.previewTab === 'products' ? ' is-active' : '')}>
		  <Grid
		    id={'configuration-products'}
			title={'Products'}
			theme={'scrapper'}
			height={400}
			data={[]}
			flexScrollSensitive={false}
			selModel={'cells'}
			cellTrackOver={true}
			defaults={{
			  sortable: true,
			  draggable: true,
			  resizable: true
			}}
			columns={this.getProductsColumns()}>
		  </Grid>
            </div>
            <div id="preview-panel-variants" role="tabpanel" aria-labelledby="preview-tab-variants"
              aria-hidden={this.state.previewTab !== 'variants'}
              className={'preview-panel' + (this.state.previewTab === 'variants' ? ' is-active' : '')}>
		  <Grid
		    id={'configuration-varients'}
			title={'Variants'}
			theme={'scrapper'}
			height={400}
			data={[]}
			flexScrollSensitive={false}
			selModel={'cells'}
			cellTrackOver={true}
			defaults={{
			  sortable: true,
			  draggable: true,
			  resizable: true
			}}
			columns={this.getVarientsColumns()}>
		  </Grid>
            </div>
          </section>
		</div>
      );
  }

  componentDidMount() {
    $(document).on('mouseenter.scrapePreview', '.fancy-tooltip:has(.scrape-preview)', () => {
      clearTimeout(Fancy.tip.timeout);
    }).on('mouseleave.scrapePreview', '.fancy-tooltip:has(.scrape-preview)', () => Fancy.tip.hide())
      .on('mouseenter.scrapePreview focusin.scrapePreview click.scrapePreview', '.scrape-preview-button', function() {
        Fancy.getWidget('configuration-products').celltip.stopped = true;
        Fancy.getWidget('configuration-varients').celltip.stopped = true;
        const rect = this.getBoundingClientRect();
        Fancy.tip.update(this.getAttribute('data-preview'));
        Fancy.tip.show(Math.max(8, Math.min(rect.left, window.innerWidth - 440)) + window.scrollX,
          Math.max(8, Math.min(rect.bottom, window.innerHeight - 340)) + window.scrollY);
      }).on('focusout.scrapePreview', '.scrape-preview-button', () => Fancy.tip.hide(500))
      .on('keydown.scrapePreview', '.scrape-preview-button, .scrape-preview', event => {
        if (event.key === 'Escape') Fancy.tip.hide();
      });
  }

  componentWillUnmount() {
    $(document).off('.scrapePreview');
  }

  loadPickerPage() {
    const url = Fancy.getWidget('configuration-current-url-field').get();
    const site = this.activeSite;
    const requestId = ++this.pickerRequestId;
    const isCurrent = () => requestId === this.pickerRequestId && site === this.activeSite &&
      url === Fancy.getWidget('configuration-current-url-field').get();
    this.setState({pickerBusy: true, pickerStatus: 'Loading page snapshot…', pickerSnapshot: null,
      pickerXpath: '', pickerResult: null});
    $.ajax({url: '/api/v1/selector-picker/', type: 'POST', dataType: 'json',
      data: JSON.stringify({action: 'fetch', url, dynamic_content: Fancy.getWidget('run-button-dynamic').get()}),
      success: response => {
        if (!isCurrent()) return;
        const snapshot = response.data;
        this.setState({pickerSnapshot: {...snapshot, previewHtml: pickerDocument(snapshot.html, snapshot.url)},
          pickerStatus: 'Click the value you want on the page.'});
      },
      error: response => {
        if (isCurrent())
          this.setState({pickerStatus: (response.responseJSON || {}).error || 'Could not load the page.'});
      },
      complete: () => {
        if (requestId === this.pickerRequestId && site === this.activeSite)
          this.setState(isCurrent() ? {pickerBusy: false} :
            {pickerBusy: false, pickerStatus: 'URL changed. Load current URL again.'});
      }});
  }

  bindPickerFrame() {
    const document = this.pickerFrame && this.pickerFrame.contentDocument;
    if (!document) return;
    document.addEventListener('click', event => {
      event.preventDefault();
      const xpath = xpathForElement(event.target, this.state.pickerField);
      if (!xpath) {
        this.setState({pickerStatus: 'Click a product link for this field.'});
        return;
      }
      this.setState({pickerXpath: xpath, pickerResult: null, pickerStatus: 'Checking matches…'}, () => this.validatePickerXpath());
    }, true);
  }

  validatePickerXpath() {
    const snapshot = this.state.pickerSnapshot;
    if (!snapshot) return;
    const xpath = this.state.pickerXpath;
    const field = this.state.pickerField;
    const requestId = ++this.pickerRequestId;
    this.setState({pickerBusy: true, pickerResult: null, pickerStatus: 'Checking matches…'});
    $.ajax({url: '/api/v1/selector-picker/', type: 'POST', dataType: 'json',
      data: JSON.stringify({action: 'validate', html: snapshot.html, xpath}),
      success: response => {
        if (requestId === this.pickerRequestId && snapshot === this.state.pickerSnapshot &&
            xpath === this.state.pickerXpath && field === this.state.pickerField)
          this.setState({pickerResult: response.data, pickerStatus: 'Review the samples before using this XPath.'});
      },
      error: response => {
        if (requestId === this.pickerRequestId)
          this.setState({pickerStatus: (response.responseJSON || {}).error || 'Could not check the XPath.'});
      },
      complete: () => {
        if (requestId === this.pickerRequestId) this.setState({pickerBusy: false});
      }});
  }

  usePickerXpath() {
    const field = this.state.pickerField;
    const widget = Fancy.getWidget(field === 'product_link' ? 'configuration-links-textarea' : 'configuration-products-textarea');
    try {
      widget.set(insertPickerXpath(widget.get(), field, this.state.pickerXpath));
      this.setState({pickerStatus: 'XPath placed in the config. Use Save to keep it.'});
    } catch (error) {
      this.setState({pickerStatus: 'Config JSON is invalid or this field is missing. Fix it before using the XPath.'});
    }
  }

  selectPreviewTab(tab, focus = false) {
    saveWorkspace('previewTab', tab);
    this.setState({previewTab: tab}, () => {
      if (focus) document.getElementById('preview-tab-' + tab).focus();
    });
  }

  getPreviewHtml(value, title, isJson) {
    let text = value == null ? '' : String(value);
    if (isJson) {
      try { text = JSON.stringify(typeof value === 'string' ? JSON.parse(value) : value, null, 2); }
      catch (error) { /* Show the original value if it is not JSON. */ }
    } else {
      text = new DOMParser().parseFromString(text, 'text/html').body.textContent;
    }
    const escaped = $('<div>').text(text).html().replace(/\{/g, '&#123;').replace(/\}/g, '&#125;');
    return '<section class="scrape-preview" tabindex="0" aria-label="' + title + '"><strong>' + title +
      '</strong><pre>' + escaped + '</pre></section>';
  }

  renderPreviewCell(o, title, isJson) {
    const preview = this.getPreviewHtml(o.value, title, isJson);
    o.value = $('<button>').attr({type: 'button', class: 'scrape-preview-button',
      'aria-label': 'Preview ' + title, 'data-preview': preview})
      .text($('<div>').html(preview).find('pre').text()).prop('outerHTML');
    return o;
  }
  
  getFormItems() {
    return [{
	  type: 'line',
	  items: [{
	    label: 'Suppliers',
	    type: 'combo',
		labelWidth: 70,
		id: 'configuration-combo-suppliers',
		data: [],
		displayKey: 'name',
		valueKey: 'id',
		events: [{
		  change: this.onSupplierChange,
		  scope: this
		},{
		  empty: this.onSupplierClear,
		  scope: this
		}],
		emptyText: 'Select Supplier'
	  },{
		label: false,
		width: 75,
		buttonText: ' New ',
		handler: this.onClickNewSupplier,
		scope: this,
		type: 'button'
	  },{
	    label: 'Websites',
	    type: 'combo',
		disabled: true,
		id: 'configuration-combo-sites',
		emptyText: 'Select Site',
		displayKey: 'website_name',
		valueKey: 'website_id',
		data: [],
		events: [{
		  change: this.onSiteChange,
		  scope: this
		},{
		  empty: this.onSiteClear,
		  scope: this
		}]
	  },{
		label: false,
		width: 50,
		handler: this.onClickConfig,
		scope: this,
		disabled: true,
		id: 'configuration-button-wrench',
		imageCls: 'button-wrench',
		type: 'button'
	  },{
		label: false,
		width: 75,
		disabled: true,
		id: 'configuration-sites-button',
		buttonText: ' New ',
		handler: this.onClickNewSite,
		scope: this,
		type: 'button'
	  }]
	}];
  }
  
  getFormBBar() {
    return [{hidden: true, cls: 'error-text-field-cls', id: 'configuration-run-error-text', text: '', type: 'text'}, 'side', {
      disabled: true, id: 'configuration-run-button', text: ' Run Scrape ', handler: this.onClickRun, scope: this
    }];
  }
  getFormButtons() { return []; }
  
  getFormItems2() {
	return [{
	  type: 'line',
	  items: [{
	    label: 'Current URL',
		disabled: true,
		width: 750,
		id: 'configuration-current-url-field',
	    type: 'string'
	  },{
		type: 'button',
		id: 'configuration-button-process',
		label: false,
		disabled: true,
		width: 75,
		buttonText: ' Process ',
		handler: this.onProcessClick,
	    scope: this
	  }]
	}];
  }
    
  getFormItems3() {
	return [{
	  type: 'line',
	  defaults: {
	    labelAlign: 'top'
	  },
	  items: [{
		label: 'Links',
		id: 'configuration-links-textarea',
		disabled: true,
		height: 330,
	    type: 'textarea'
	  },{
		label: 'Products',
		id: 'configuration-products-textarea',
		disabled: true,
		height: 330,
		type: 'textarea'
	  }]
	}];
  }
  
  getLinksColumns() {
    return [{
	  title: 'URL',
	  index: 'url',
	  render: function(o){
		o.value = '<a href="#'+o.value+'">'+o.value+'</a>';
		  
		return o;
	  },
	  flex: 1
	},{
	  title: 'Type',
	  render: function(o){
		switch(o.value){
		  case 0:
		    o.value = 'Category';
		    break;
		  case 1:
		    o.value = 'Product';
		    break;
		}
		
		return o;  
	  },
	  index: 'type'
	}];
  }
  
  getProductsColumns() {
	return [{
	  title: 'Name',
	  index: 'name'
	},{
	  title: 'Description',
	  index: 'description',
	  cellTip: o => this.getPreviewHtml(o.value, 'Product description', false),
	  render: o => this.renderPreviewCell(o, 'Product description', false),
	  flex: 1
	},{
	  title: 'Category 1',
	  index: 'category_1'
	},{
	  title: 'Category 2',
	  index: 'category_2'
	},{
	  title: 'Category 3',
	  index: 'category_3'
	},{
	  title: 'Url',
	  index: 'url',
	  flex: 1
	},{
	  title: 'Additional',
	  index: 'additional',
	  cellTip: o => this.getPreviewHtml(o.value, 'Product additional data', true),
	  render: o => this.renderPreviewCell(o, 'Product additional data', true),
	  flex: 1
	},{
	  title: 'Images',
	  width: 150,
	  cellTip: function(o){
		if (!o.value) return false;
		return o.value.map(src => '<img width="50px" src="' + src + '"><br>').join('');
	  },
	  index: 'images'
	}];
  }
  
  getVarientsColumns() {
	return [{
	  index: 'id',
	  hidden: true
	},{
	  title: 'Product Code',
	  index: 'product_code'
	},{
	  title: 'Additional',
	  index: 'additional',
	  cellTip: o => this.getPreviewHtml(o.value, 'Additional data', true),
	  render: o => this.renderPreviewCell(o, 'Additional data', true),
	  flex: 1
	}];
  }
  
  loadDataInCombos(supplier_id, site_id) {
	var me = this;
	  
	$.ajax({
	  url: '/api/v1/suppliers/',
	  success: function(response){
	    var suppliers = [],
		  combo = Fancy.getWidget('configuration-combo-suppliers');
		
		Fancy.each(response.data, function(item, name){
		  var supplier = {
			name: name,
			sites: item.websites,
			id: item.supplier_id
		  };
			
		  me.sitesMap[item.supplier_id] = supplier;		  
		  suppliers.push(supplier);
		});
		
		combo.setData(suppliers);
		
		if(supplier_id){
		  combo.set(supplier_id);
		  if(site_id) Fancy.getWidget('configuration-combo-sites').set(site_id);
		}
		else restoreSelection('configurationSelection', suppliers, combo, Fancy.getWidget('configuration-combo-sites'));
	  }
	});
  }
  
  onSupplierChange(combo, value) {
	var me = this,
	  sites = this.sitesMap[value].sites,
	  combo = Fancy.getWidget('configuration-combo-sites'),
	  button = Fancy.getWidget('configuration-sites-button'),
	  buttonRun = Fancy.getWidget('configuration-run-button'),
	  buttonProccess = Fancy.getWidget('configuration-button-process'),
	  buttonSave = Fancy.getWidget('configuration-save-config-button'),
	  buttonWrench = Fancy.getWidget('configuration-button-wrench'),
	  fieldLinks = Fancy.getWidget('configuration-links-textarea'),
	  fieldProducts = Fancy.getWidget('configuration-products-textarea'),
	  errorField = Fancy.getWidget('configuration-run-error-text'),
	  fieldSites = Fancy.getWidget('configuration-combo-sites'),
	  fieldInitialUrl = Fancy.getWidget('configuration-initial-url-field'),
	  form = Fancy.getWidget('configuration-form-1'),
	  dynamicSwitcher = Fancy.getWidget('run-button-dynamic');
	  
	if(me.statusInt){
	  clearInterval(me.statusInt);
	  delete me.statusInt;
	}
	
	buttonWrench.disable();
	combo.clear();
	combo.setData(sites);
	combo.enable();
	button.enable();
	buttonRun.disable();
	buttonProccess.disable();
	buttonSave.disable();
	fieldLinks.disable();
	fieldProducts.disable();
	fieldSites.enable();
	errorField.hide();
	fieldInitialUrl.disable();
	dynamicSwitcher.disable();
	
	form.hideBar('buttons');
	
	this.activeSupplier = value;
	saveWorkspace('configurationSelection', {supplier: value});
  }
  
  onSupplierClear() {
	saveWorkspace('configurationSelection', {});
	delete this.activeSupplier;
	var me = this,
	  combo = Fancy.getWidget('configuration-combo-sites'),
	  button = Fancy.getWidget('configuration-sites-button'),
	  buttonRun = Fancy.getWidget('configuration-run-button'),
	  buttonProccess = Fancy.getWidget('configuration-button-process'),
	  buttonSave = Fancy.getWidget('configuration-save-config-button'),
	  fieldLinks = Fancy.getWidget('configuration-links-textarea'),
	  fieldProducts = Fancy.getWidget('configuration-products-textarea'),
	  fieldSites = Fancy.getWidget('configuration-combo-sites'),
	  errorField = Fancy.getWidget('configuration-run-error-text'),
	  form = Fancy.getWidget('configuration-form-1'),
	  dynamicSwitcher = Fancy.getWidget('run-button-dynamic');
	
	if(me.statusInt){
	  clearInterval(me.statusInt);
	  delete me.statusInt;
	}
	
	combo.clear();
	combo.disable();
	button.disable();
	buttonProccess.disable();
	buttonRun.disable();	
	buttonSave.disable();
	fieldLinks.disable();
	fieldProducts.disable();
	fieldSites.disable();
	errorField.hide();
	form.hideBar('buttons');
	dynamicSwitcher.disable();
  }
  
  initStatusInterval() {
    var me = this;
    $.ajax({url: '/api/v1/status/' + me.activeSite, success: function(response) {
      var button = Fancy.getWidget('configuration-run-button');
      if (response.data.scrape_enabled) { button.enable(); } else { button.disable(); }
      me.statusInt = setTimeout(function() { me.initStatusInterval(); }, 3000);
    }});
  }
  
  onSiteChange(combo, value) {
	var me = this,
	  button = Fancy.getWidget('configuration-sites-button'),
	  buttonRun = Fancy.getWidget('configuration-run-button'),
	  buttonProccess = Fancy.getWidget('configuration-button-process'),
	  buttonSave = Fancy.getWidget('configuration-save-config-button'),
	  buttonWrench = Fancy.getWidget('configuration-button-wrench'),
	  fieldInitialUrl = Fancy.getWidget('configuration-initial-url-field'),
	  fieldCurrentUrl = Fancy.getWidget('configuration-current-url-field'),
	  iframe = document.querySelector('#iframe'),
	  fieldLinks = Fancy.getWidget('configuration-links-textarea'),
	  fieldProducts = Fancy.getWidget('configuration-products-textarea'),
	  errorField = Fancy.getWidget('configuration-run-error-text'),
	  form = Fancy.getWidget('configuration-form-1');
	
	fieldInitialUrl.enable();
	button.enable();
	buttonRun.enable();
	buttonProccess.enable();
	buttonSave.enable();
	buttonWrench.enable();
	fieldLinks.enable();
	fieldProducts.enable();
	errorField.hide();
	
	form.showBar('buttons');
	
	me.activeSite = value;
	this.pickerRequestId += 1;
	this.setState({pickerSnapshot: null, pickerXpath: '', pickerResult: null, pickerBusy: false, pickerStatus: ''});
	saveWorkspace('configurationSelection', {supplier: me.activeSupplier, site: value});
	
	if(me.statusInt){
	  clearInterval(me.statusInt);
	  delete me.statusInt;
	}
	
	me.initStatusInterval();
	
	$.ajax({
	  url: '/api/v1/config/' + value,
	  success: function(response){
		var data = response.data[0];
		
		if(!data){
		  fieldInitialUrl.set('');
		  fieldCurrentUrl.set('');
		  fieldLinks.set('');
		  fieldProducts.set('');
		  
		  iframe.src = '';
		  
		  return;
		}
		
		var initial_url = data.initial_url;
				
		fieldInitialUrl.set(initial_url);
		fieldInitialUrl.enable();
		fieldCurrentUrl.set(initial_url);
		fieldCurrentUrl.enable();
		var isNewSite = isBlankConfig(data.config_links) && isBlankConfig(data.config_products);

		fieldLinks.set(isNewSite ? CONFIG_TEMPLATE_LINKS :
		  JSON.stringify(data.config_links).replace(/\{/g, '\{\n').replace(/\}/g, '\n\}'));
		
		fieldProducts.set(isNewSite ? CONFIG_TEMPLATE_PRODUCTS :
		  JSON.stringify(data.config_products).replace(/\{/g, '\{\n').replace(/\}/g, '\n\}'));
		
		iframe.src = initial_url;
		
		$.ajax({
		  url: '/api/v1/config/' + value,
		  success: function(response){
			if(!response.data.length){
			  return;
			}
			
			var item = response.data[0],
			  dynamicSwitcher = Fancy.getWidget('run-button-dynamic');
			
			dynamicSwitcher.set(item.dynamic_content);
			dynamicSwitcher.enable();
		  }
		});
	  }
	});
  }
  
  onSiteClear() {
	delete this.activeSite;
	this.pickerRequestId += 1;
	this.setState({pickerSnapshot: null, pickerXpath: '', pickerResult: null, pickerBusy: false, pickerStatus: ''});
	saveWorkspace('configurationSelection', {supplier: this.activeSupplier});
	var me = this,
	  buttonRun = Fancy.getWidget('configuration-run-button'),
	  buttonProccess = Fancy.getWidget('configuration-button-process'),
	  buttonSave = Fancy.getWidget('configuration-save-config-button'),
	  buttonWrench = Fancy.getWidget('configuration-button-wrench'),
	  fieldLinks = Fancy.getWidget('configuration-links-textarea'),
	  fieldProducts = Fancy.getWidget('configuration-products-textarea'),
	  errorField = Fancy.getWidget('configuration-run-error-text'),
	  form = Fancy.getWidget('configuration-form-1'),
	  dynamicSwitcher = Fancy.getWidget('run-button-dynamic');
	
	if(me.statusInt){
	  clearInterval(me.statusInt);
	  delete me.statusInt;
	}
	
	form.hideBar('buttons');
	buttonRun.disable();
	buttonProccess.disable();
	buttonSave.disable();
	buttonWrench.disable();
	fieldLinks.disable();
	fieldProducts.disable();
	errorField.hide();
	dynamicSwitcher.disable();
  }
  
  onProcessClick(button, retryRequest) {
	var fieldInitialUrl = Fancy.getWidget('configuration-initial-url-field'),
	  fieldCurrentUrl = Fancy.getWidget('configuration-current-url-field'),
	  fieldLinks = Fancy.getWidget('configuration-links-textarea'),
	  fieldProducts = Fancy.getWidget('configuration-products-textarea'),
	  configLinks = retryRequest ? retryRequest.config_links : JSON.stringify(JSON.parse(fieldLinks.get())),
	  configProducts = retryRequest ? retryRequest.config_products : JSON.stringify(JSON.parse(fieldProducts.get())),
	  gridLinks = Fancy.getWidget('configuration-links'),
	  gridVarients = Fancy.getWidget('configuration-varients'),
	  gridProducts = Fancy.getWidget('configuration-products');
	 const processButton = Fancy.getWidget('configuration-button-process');
	 const currentUrl = retryRequest ? retryRequest.current_url : fieldCurrentUrl.get();
	 this.previewRequestData = retryRequest || {current_url: currentUrl,
	   dynamic_content: Fancy.getWidget('run-button-dynamic').get(), config_links: configLinks, config_products: configProducts};
	 const productPatterns = ((JSON.parse(configLinks).products || {}).regexps || []).filter(pattern => pattern.trim());
	 const previewTab = !productPatterns.length || productPatterns.some(pattern => new RegExp(pattern).test(currentUrl))
	   ? 'products' : 'links';
	 saveWorkspace('previewTab', previewTab);
	 this.setState({previewTab, previewStatus: 'Loading preview…', previewError: '',
	   previewCounts: {products: 0, variants: 0, links: 0}}, () => {
	     document.querySelector('.preview-results').scrollIntoView({block: 'start'});
	     document.getElementById('preview-tab-' + previewTab).focus({preventScroll: true});
	   });
	 const previewGrids = [gridLinks, gridProducts, gridVarients];
	 processButton.disable();
	 previewGrids.forEach(grid => {
	   grid.setData([]);
	   grid.update();
	   grid.showLoadMask('Loading preview…');
	   $(grid.el.dom).attr('aria-busy', 'true');
	   $(grid.loadmask.el.dom).attr({role: 'status', 'aria-live': 'polite'});
	 });
	  
	 var iframe = document.querySelector('#iframe');
	 
	 iframe.src = currentUrl;
	 	 
	 $.ajax({
	     url: '/api/v1/process/',
		 type: 'POST',
		 dataType: 'json',
		 data: JSON.stringify(this.previewRequestData),
		 success: response => {
			var data = response.data[0];
			this.setState({previewStatus: 'Preview complete.', previewCounts: {
			  products: (data.products || []).length, variants: (data.variants || []).length,
			  links: (data.links || []).length}});
			  
		    gridLinks.setData(data.links || []);
			gridLinks.update();
			
		    gridVarients.setData(data.variants || []);
			gridVarients.update();
			
		    gridProducts.setData(data.products || []);
			gridProducts.update();
		 },
		 error: e => {
		   this.setState({previewStatus: 'Preview failed. Check the URL and configuration, then try again.',
		     previewError: e.responseText || 'No response received from the server.'});
		 },
		 complete: () => {
		   previewGrids.forEach(grid => {
		     grid.hideLoadMask();
		     $(grid.el.dom).attr('aria-busy', 'false');
		   });
		   if (this.activeSite) processButton.enable();
		 }
	 });
  }
  
  onClickRun(button) {
	var me = this,
	  grid = Fancy.getWidget('runs-grid-suppliers'),
	  errorField = Fancy.getWidget('configuration-run-error-text');
	  
	  $.ajax({
	    url: '/api/v1/runs/',
	    type: 'POST',
		dataType: 'json',
	    data: JSON.stringify({
		  website_id: this.activeSite,
		  interval: 1,
		  next_scrape: Fancy.Date.format(new Date(), 'd.m.Y')
	    }),
	    success: function(){
		  //grid.load();
		  errorField.hide();
		  
		  $('.header-list .active').removeClass('active');
		  $('.body-runs').addClass('active');
		  $('.header-list li a[index="0"]').addClass('active');
		  $('.body-configuration').removeClass('active');
		  
		  clearInterval(me.statusInt);
		  delete me.statusInt;
		  //me.initStatusInterval();
		  me.waitForConfigActiveInt = setInterval(function(){
			if($('.body-configuration').hasClass('active')){
			  me.initStatusInterval();
			  clearInterval(me.waitForConfigActiveInt);
			  delete me.waitForConfigActiveInt;
			  grid.load();
			}
		  }, 1000);
	    },
		error: function(response){
		  errorField.show();
		  errorField.el.dom.innerHTML = JSON.parse(response.responseText).error;
		}
	  });
  }
  
  onClickNewSupplier() {
	var self = this;

	Fancy.getWidget('configuration-combo-suppliers').clear();
	this.onSupplierClear();
	this.onSiteClear();
	Fancy.getWidget('configuration-initial-url-field').set('');
	Fancy.getWidget('configuration-current-url-field').set('');
	Fancy.getWidget('configuration-links-textarea').set(CONFIG_TEMPLATE_LINKS);
	Fancy.getWidget('configuration-products-textarea').set(CONFIG_TEMPLATE_PRODUCTS);

	if(!this.formNewSupplier){
	  this.formNewSupplier = new Fancy.Form({
		 theme: 'scrapper',
		 window: true,
		 draggable: true,
		 title: {
			text: 'New Supplier',
			tools: [{
			  text: 'Hide',
			  handler: function(){
				this.hide();
			  }
			}]
		 },
		 items: [{
		   label: 'Supplier',
		   name: 'supplier'
		 }],
		 buttons: [{
		  id: 'configuration-supplier-error',
		  cls: 'error-text-field-cls',
		  type: 'text',
		  hidden: true		  
		 },'side', {
		   text: 'Save',
		   handler: function(){
		     var me = this;
			 
			  $.ajax({
				url: '/api/v1/suppliers/',
				type: 'POST',
				dataType: 'json',
				data: JSON.stringify({
				  supplier_name: me.get('supplier')
				}),
				success: function(response){
				  me.hide();
				  var supplier_id = response.data.supplier_id;
				  var errorField = Fancy.getWidget('configuration-supplier-error');
				  
				  self.loadDataInCombos(supplier_id);
				  errorField.hide();
				},
				error: function(response){
				  var errorField = Fancy.getWidget('configuration-supplier-error');
				  
				  errorField.show();
				  errorField.el.dom.innerHTML = JSON.parse(response.responseText).error;
				}
			  });
		   }
		 }],
		 width: 400,
		 height: 150,
		 events: [{
			init: function(){
				this.show();
			}			
		 }]
	  });
	  
	  return;
	}
	else{
	  var errorField = Fancy.getWidget('configuration-supplier-error');
	  
	  errorField.hide();
	}
	
	this.formNewSupplier.show();
  }
  
  onClickNewSite() {
	var self = this;
	  
	if(!this.formNewSite){
	  this.formNewSite = new Fancy.Form({
		 theme: 'scrapper',
		 window: true,
		 draggable: true,
		 title: {
			text: 'New Site',
			tools: [{
			  text: 'Hide',
			  handler: function(){
				this.hide();
			  }
			}]
		 },
		 items: [{
		   type: 'hidden',
		 },{
		   label: 'Name',
		   name: 'name'
		 },{
		   label: 'Url',
		   name: 'url'
		 }],
		 buttons: [{
		   id: 'configuration-site-error',
		   cls: 'error-text-field-cls',
		   type: 'text',
		   hidden: true
	     },'side',{
			text: 'Save',
			handler: function(){
			  var me = this;
				
			  $.ajax({
				url: '/api/v1/websites/',
				type: 'POST',
				dataType: 'json',
				data: JSON.stringify({
				  website_name: me.get('name'),
				  supplier_id: self.activeSupplier, 
				  url: me.get('url')
				}),
				success: function(response){
				  me.hide();
				  var errorField = Fancy.getWidget('configuration-site-error');
				  
				  self.loadDataInCombos(self.activeSupplier, response.data.website_id);
				  document.querySelector('.configuration-settings').open = true;
				  errorField.hide();
				},
				error: function(response){
				  var errorField = Fancy.getWidget('configuration-site-error');
				  
				  errorField.show();
				  errorField.el.dom.innerHTML = JSON.parse(response.responseText).error;
				}
			  });
			}
		 }],
		 width: 400,
		 height: 200,
		 events: [{
			init: function(){
				this.show();
			}			
		 }]
	  });
	  
	  return;
	}
	else{
	  var errorField = Fancy.getWidget('configuration-site-error');
	  
	  errorField.hide();
	}
	
	
	this.formNewSite.show();
  }
  
  initController() {
	Fancy.defineControl('configuration-links', {
	  controls: [{
		event: 'cellclick',
		selector: 'a',
		handler: 'onClickLink'
	  }],
	  onClickLink: function(grid, o){
		o.e.preventDefault();
		var field = Fancy.getWidget('configuration-current-url-field');
		var form = Fancy.getWidget('configuration-form-2');
		
		field.set(o.value);
		
		form.el.dom.scrollIntoView();
	  }
	});
  }
  
  ons(){
	$(window).bind('resize', function(){
	  var iframe = Fancy.get('iframe');
		
	  iframe.css('width', $('.body-configuration').width() - 4);
	});
  }
  
  onClickConfig() {
    var me = this;
	
	if(!me.formEditSiteConfig){
	  me.formEditSiteConfig = new Fancy.Form({
		 theme: 'scrapper',
		 window: true,
		 draggable: true,
		 width: 350,
		 height: 210,
		 title: {
			text: 'Edit Site Scrape Config',
			tools: [{
			  text: 'Hide',
			  handler: function(){
				this.hide();
			  }
			}]
		 },
		 items: [{
		   label: 'Interval',
		   name: 'scrape_interval',
		   min: 1,
		   spin: true,
		   type: 'number',
		   events: [{
			 key: function(){
			   me.formEditSiteConfig.buttons[0].enable();
			 }			 
		   }]
		 },{
		   label: 'Next Scrape',
		   name: 'next_scrape',
		   type: 'date',
		   format: {
			write: 'Y-m-dTH:i:s',
			edit: 'Y-m-d H:i:s'
		   },
		   events: [{
			 key: function(){
			   me.formEditSiteConfig.buttons[0].enable();
			 }			 
		   }]
		 }],
		 events: [{
		   init: function(){
		     this.show();
			 this.buttons[0].disable();
		   }
		 }],
		 buttons: ['side', {
		   text: 'Save',
		   disabled: true,
		   handler: function() {
			 var data = this.get();
			 
			 data.scrape_interval = Number(data.scrape_interval);
			 
			 $.ajax({
			   url: '/api/v1/settings/' + me.activeSite,
			   type: 'POST',
			   dataType: 'json',
			   data: JSON.stringify(data),
			   success: function(response){
				 me.formEditSiteConfig.hide();				
			   }
			 });
		   }
		 }]
	  });
	}
	else{
	  me.formEditSiteConfig.show();
	  me.formEditSiteConfig.buttons[0].disable();
	}
	
	$.ajax({
	  url: '/api/v1/settings/' + this.activeSite,
	  success: function(response){
		var item = response.data[0];
		
		if(item.next_scrape){
		  item.next_scrape = Fancy.Date.parse(item.next_scrape, 'Y-m-d H:i:s');
		}
		else{
		  delete item.next_scrape;
		}
		
		me.formEditSiteConfig.set(item);
		me.formEditSiteConfig.buttons[0].disable();
	  }
	});
  }
  

}

export default Configuration;
