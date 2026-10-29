import React, { Component } from 'react';

import $ from 'jquery';

import {Fancy, Form, Grid} from 'fancygrid-react';
import {saveWorkspace, restoreSelection} from '../workspace';

class Data extends React.Component {
  constructor(props) {
    super(props);
    this.state = {products: [], query: '', category1: '', category2: '', category3: '', loading: false, error: ''};
	
	//this.loadDataInCombos();
	
	this.sitesMap = {};
	this.activeSite;
	
	this.initController();
  }

  render() {
	  var me = this;
	  
      return (
        <div className="body-data">
          <div className="screen-heading">
            <h1>Data</h1>
            <p>Explore collected products and variants, then export what you need.</p>
          </div>
		    <Form
			  id={'data-form-1'}
		      height={80}
			  theme={'scrapper'}
			  style={{
				'margin-top': '35px'
			  }}
			  events={[{
				init: function(){
				  me.loadDataInCombos();
				}
			  }]}
			  items={this.getFormItems()}>
			</Form>
          <div className="data-filters">
            <label>Search products
              <input type="search" placeholder="Product name or SKU" value={this.state.query}
                disabled={!this.activeSite || this.state.loading}
                onChange={event => this.setState({query: event.target.value}, () => this.applyFilters())} />
            </label>
            <label>Category 1
              <select value={this.state.category1} disabled={!this.activeSite || this.state.loading}
                onChange={event => this.setState({category1: event.target.value, category2: '', category3: ''}, () => this.applyFilters())}>
                <option value="">All category 1 values</option>
                {this.getCategoryOptions(1).map(category => <option key={category} value={category}>{category}</option>)}
              </select>
            </label>
            <label>Category 2
              <select value={this.state.category2} disabled={!this.activeSite || this.state.loading}
                onChange={event => this.setState({category2: event.target.value, category3: ''}, () => this.applyFilters())}>
                <option value="">All category 2 values</option>
                {this.getCategoryOptions(2).map(category => <option key={category} value={category}>{category}</option>)}
              </select>
            </label>
            <label>Category 3
              <select value={this.state.category3} disabled={!this.activeSite || this.state.loading}
                onChange={event => this.setState({category3: event.target.value}, () => this.applyFilters())}>
                <option value="">All category 3 values</option>
                {this.getCategoryOptions(3).map(category => <option key={category} value={category}>{category}</option>)}
              </select>
            </label>
            <button type="button" disabled={!this.state.query && !this.state.category1 && !this.state.category2 && !this.state.category3}
              onClick={() => this.setState({query: '', category1: '', category2: '', category3: ''}, () => this.applyFilters())}>Clear filters</button>
            <button type="button" disabled={this.state.loading || !this.getFilteredProducts().length}
              onClick={() => this.exportFiltered()}>Export visible rows</button>
          </div>
          <p className="data-filter-note" role="status">{this.state.error || 'Export visible rows uses your filters. Export all rows includes the whole website.'}</p>
		    <Grid
			  id={'data-products'}
			  title={'Product Variants'}
			  theme={'scrapper'}
			  style={{
				'margin-top': '35px'
			  }}
			  controllers={['data-links']}
			  height={400}
			  tbar={this.getFormButtons()}
			  bbar={[{
			    type: 'text',
			    id: 'data-product-total',
			    text: 'Showing 0 of 0 products scraped (including variants)'
			  }]}
			  data={[]}
			  flexScrollSensitive={false}
			  emptyText={'Select a supplier and website to explore collected products.'}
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
      );
  }

  getCategoryOptions(level) {
    return [...new Set(this.state.products.filter(product =>
      (level === 1 || !this.state.category1 || product.category1 === this.state.category1) &&
      (level !== 3 || !this.state.category2 || product.category2 === this.state.category2))
      .map(product => product['category' + level]).filter(Boolean))].sort();
  }

  getFilteredProducts() {
    const query = this.state.query.trim().toLowerCase();
    return this.state.products.filter(product =>
      (!query || [product.name, product.product_code].some(value => (value || '').toLowerCase().includes(query))) &&
      (!this.state.category1 || product.category1 === this.state.category1) &&
      (!this.state.category2 || product.category2 === this.state.category2) &&
      (!this.state.category3 || product.category3 === this.state.category3));
  }

  exportFiltered() {
    const filters = new URLSearchParams({q: this.state.query.trim(), category1: this.state.category1,
      category2: this.state.category2, category3: this.state.category3});
    window.location.href = '/api/v1/csv/' + this.activeSite + '?' + filters;
  }

  applyFilters() {
    const rows = this.getFilteredProducts();
    const grid = Fancy.getWidget('data-products');
    grid.setData(rows);
    grid.update();
    grid.scroller.update();
    Fancy.getWidget('data-product-total').set('Showing ' + rows.length.toLocaleString() + ' of ' +
      this.state.products.length.toLocaleString() + ' products scraped (including variants)');
  }
  
  getProductsColumns() {
	return [{
	  title: 'Product Code',
	  index: 'product_code'
	},{
	  title: 'Name',
	  index: 'name'
	},{
	  title: 'Description',
	  index: 'description',
	  render: function(o){
		o.value = String(o.value || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
		return o;
	  }
	},{
	  title: 'Category1',
	  index: 'category1'
	},{
	  title: 'Category2',
	  index: 'category2'
	},{
	  title: 'Category3',
	  index: 'category3'
	},{
	  title: 'Url',
	  flex: 1,
	  minWidth: 180,
	  index: 'url',
	  render: function(o){
		o.value = '<a href="#'+o.value+'">'+o.value+'</a>';
		  
		return o;
	  }
	},{
	  title: 'Additional',
	  flex: 1,
	  minWidth: 180,
	  index: 'additional',
	  render: function(o){
        o.value = JSON.stringify(o.value);		
		return o;
	  }
	},{
	  title: 'Product Additional',
	  flex: 1,
	  minWidth: 180,
	  index: 'product_additional',
	  render: function(o){
		o.value = JSON.stringify(o.value);
		return o;
	  }
	},{
	  title: 'Product Images',
	  index: 'images',
	  flex: 1,
	  minWidth: 180,
	  cellTip: '<img width="50px;" src="{value}">',
	  render: function(o){
		o.value = '<a href="#'+o.value+'">'+o.value+'</a>';
		  
		return o;
	  }
	}];
  }
  
  getFormItems() {
	return [{
	  type: 'line',
	  items: [{
	    type: 'combo',
		id: 'data-combo-suppliers',
		data: [],
		displayKey: 'name',
		valueKey: 'id',
		emptyText: 'Select Supplier',
	    label: 'Suppliers',
		events: [{
		  change: this.onSupplierChange,
		  scope: this
		},{
		  empty: this.onSupplierClear,
		  scope: this
		}]
	  },{
 	    type: 'combo',
		disabled: true,
		emptyText: 'Select Site',
		id: 'data-combo-sites',
		displayKey: 'website_name',
		valueKey: 'website_id',
		data: [],
	    label: 'Websites',
		events: [{
		  change: this.onSiteChange,
		  scope: this
		},{
		  empty: this.onSiteEmpty,
		  scope: this
		}]
	  }]
	}];
  }
  
  getFormButtons() {
	var me = this;
	  
	return [{
	  text: 'Export all rows',
	  id: 'button-save-csv',
	  disabled: true,
	  handler: function(){
	    window.location.href = '/api/v1/csv/' + me.activeSite;
	  }
	}];
  }
  
  loadDataInCombos() {
	var me = this;
	  
	$.ajax({
	  url: '/api/v1/suppliers/',
	  success: function(response){
	    var suppliers = [],
		  combo = Fancy.getWidget('data-combo-suppliers'),
		  buttonSaveCSV = Fancy.getWidget('button-save-csv');
		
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
		buttonSaveCSV.disable();
		restoreSelection('dataSelection', suppliers, combo, Fancy.getWidget('data-combo-sites'));
	  }
	});
  }
  
  onSupplierChange(combo, value) {
	this.activeSupplier = value;
	saveWorkspace('dataSelection', {supplier: value});
	var sites = this.sitesMap[value].sites,
	  combo = Fancy.getWidget('data-combo-sites'),
	  buttonSaveCSV = Fancy.getWidget('button-save-csv');
	
	combo.clear();
	combo.setData(sites);
	combo.enable();
	
	buttonSaveCSV.disable();
  }
  
  onSiteChange(combo, value) {
	var grid = Fancy.getWidget('data-products'),
	  buttonSaveCSV = Fancy.getWidget('button-save-csv');
	  
	this.activeSite = value;
	saveWorkspace('dataSelection', {supplier: this.activeSupplier, site: value});
	
	grid.showLoadMask();
	this.setState({products: [], query: '', category1: '', category2: '', category3: '', loading: true, error: ''}, () => this.applyFilters());
	buttonSaveCSV.disable();
	
	$.ajax({
	  url: '/api/v1/data/' + value,
	  success: response => {
		if (this.activeSite !== value) return;
		this.setState({products: response.data, loading: false}, () => this.applyFilters());
		grid.hideLoadMask();
		
		if(response.data.length){
		  buttonSaveCSV.enable();
		}
	  },
	  error: () => {
		if (this.activeSite !== value) return;
		this.setState({loading: false, error: 'Could not load products. Select the website again to retry.'});
		grid.hideLoadMask();
	  }
	});
  }
  
  onSiteEmpty(){
	saveWorkspace('dataSelection', {supplier: this.activeSupplier});
	var grid = Fancy.getWidget('data-products'),
	  buttonSaveCSV = Fancy.getWidget('button-save-csv');
	  
	delete this.activeSite;
	
	buttonSaveCSV.disable();
	this.setState({products: [], query: '', category1: '', category2: '', category3: '', loading: false, error: ''}, () => this.applyFilters());
	grid.hideLoadMask();
  }
  
  onSupplierClear(){
	delete this.activeSupplier;
	saveWorkspace('dataSelection', {});
	var grid = Fancy.getWidget('data-products'),
	  combo = Fancy.getWidget('data-combo-sites'),
	  buttonSaveCSV = Fancy.getWidget('button-save-csv');
	  
	delete this.activeSite;
	
	combo.clear();
	combo.disable();
	
	buttonSaveCSV.disable();
	this.setState({products: [], query: '', category1: '', category2: '', category3: '', loading: false, error: ''}, () => this.applyFilters());
	grid.hideLoadMask();
  }
  
  initController() {
	Fancy.defineControl('data-links', {
	  controls: [{
		event: 'cellclick',
		selector: 'a',
		handler: 'onClickLink'
	  }],
	  onClickLink: function(grid, o){
		o.e.preventDefault();
		
		window.open(o.value);
	  }
	});
  }
}

export default Data;
