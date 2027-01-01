// The Devices screen, for admins: what was found on the network, adding it,
// and pairing it with the PIN the TV shows.
const Devices = {
	async init() {
		Dom.onPress( Dom.get( "devices-look" ) , () => this.refreshFound() );
		Dom.onPress( Dom.get( "devices-address" ) , () => this.addByAddress() );
		Dom.get( "devices-import" ).addEventListener( "click" , () => Dom.get( "devices-import-file" ).click() );
		Dom.get( "devices-import-file" ).addEventListener( "change" , ( event ) => this.importFile( event.target ) );
		Changes.watch( "devices" , { screen: "devices" , refresh: () => this.refresh() , hold: () => Boolean( document.querySelector( "#devices-table input" ) ) } );
		// The list may have grown since the page was opened.
		window.addEventListener( "nav" , ( event ) => { if ( event.detail.screen === "devices" ) this.refreshFound().catch( ( error ) => App.showError( error.message ) ); } );
		this.paint();
		await this.refreshFound();
	},

	async refresh() {
		await House.load();
		this.paint();
		Remote.paint();
	},

	// After adding or forgetting: both lists change.
	async refreshBoth() {
		await Promise.all( [ this.refresh() , this.refreshFound() ] );
	},

	kindText( device ) {
		return [ I18n.get( "devices." + device.kind ) , device.pair ? I18n.get( "devices.pair" ) : "" , device.model ].filter( Boolean ).join( " · " );
	},

	paint() {
		House.fillTable( "devices-table" , House.devices.map( ( device ) => this.row( device ) ) );
	},

	row( device ) {
		const tone = { connected: "success" , connecting: "info" , offline: "warning" , unpaired: "secondary" }[ device.status ];
		const notes = [ device.status === "unpaired" ? "" : device.error , device.status !== "unpaired" && device.unpaired.includes( "companion" ) ? I18n.get( "devices.apps_missing" ) : "" ].filter( Boolean );
		const pairing = device.kind !== "apple_tv" ? [] : [ "airplay" , "companion" ].map( ( protocol ) => {
			const missing = device.unpaired.includes( protocol );
			if ( !missing && protocol === "companion" ) return null;
			return House.button( I18n.get( missing ? "devices.pair_" + protocol : "devices.pair_again" ) , missing ? "primary" : "secondary" , () => this.pair( device , protocol ) );
		}).filter( Boolean ).sort( ( one , other ) => other.classList.contains( "btn-outline-primary" ) - one.classList.contains( "btn-outline-primary" ) );
		return Dom.el( "tr" , { attrs: { "data-key": "device-" + device.id } , children: [
			Dom.el( "td" , { children: [ Dom.editable( device.name , { label: I18n.get( "devices.table_name" ) , maxLength: 60 , save: ( name ) => this.rename( device , name ) } ) ] } ),
			Dom.el( "td" , { children: [ Dom.el( "div" , { text: this.kindText( device ) } ) , Dom.el( "div" , { class: "small text-body-secondary" , text: device.address } ) ] } ),
			Dom.el( "td" , { children: [ Dom.badge( I18n.get( "devices." + device.status ) , tone ),
				...notes.map( ( note ) => Dom.el( "div" , { class: "small text-body-secondary" , text: note } ) ) ] } ),
			Dom.el( "td" , { children: [ Dom.rowActions( device.name , [ ...pairing , House.button( I18n.get( "devices.forget" ) , "danger" , () => this.forget( device ) ) ] ) ] } ),
		]});
	},

	async rename( device , name ) {
		const previous = device.name;
		const set = async ( to , expect ) => {
			await Api.deviceAdmin( device.id , "rename" , { name: to , expect: expect } );
			await House.load();
			Remote.paint();
		};
		await set( name , previous );
		device.name = name;
		Undo.record( { label: I18n.get( "undo.rename_device" ) , toast: true,
			undo: async () => { await set( previous , name ); this.paint(); },
			redo: async () => { await set( name , previous ); this.paint(); } } );
	},

	// Its pairing is kept for the few minutes it can be put back in.
	async forget( device ) {
		const act = async ( what ) => {
			await Api.deviceAdmin( device.id , what );
			await this.refreshBoth();
		};
		try {
			await act( "delete" );
		} catch ( error ) {
			App.showError( error.message );
			return;
		}
		Undo.record( { label: I18n.get( "undo.deleted_device" ) , toast: true , undo: () => act( "restore" ) , redo: () => act( "delete" ) } );
	},

	// ---- found on the network ----

	async refreshFound() {
		const found = ( await Api.foundDevices() ).found;
		House.fillTable( "found-table" , found.map( ( device ) => Dom.el( "tr" , { attrs: { "data-key": "found-" + device.id } , children: [
			Dom.el( "td" , { text: device.name } ),
			Dom.el( "td" , { text: this.kindText( device ) } ),
			Dom.el( "td" , { text: device.address } ),
			Dom.el( "td" , { children: [ Dom.rowActions( device.name , [ House.button( I18n.get( "devices.add" ) , "primary" , () => this.add( { found_id: device.id } ) ) ] ) ] } ),
		]})));
	},

	async add( wanted ) {
		try {
			const device = await Api.addDevice( wanted );
			await this.refreshBoth();
			Dom.toast( House.fill( "devices.added" , { name: device.name } ) , "ok" );
		} catch ( error ) { App.showError( error.message ); }
	},

	async addByAddress() {
		const device = await Dom.form( {
			title: I18n.get( "devices.address_heading" ),
			submit: I18n.get( "devices.add" ),
			fields: [
				{ name: "address" , label: I18n.get( "devices.address_label" ) , required: true , placeholder: "192.168.1.20" , help: I18n.get( "devices.address_help" ) },
				{ name: "name" , label: I18n.get( "devices.name_label" ) , maxLength: 60 , help: I18n.get( "devices.name_help" ) },
			],
			save: ( values ) => Api.addDevice( values ),
		});
		if ( !device ) return;
		await this.refreshBoth();
		Dom.toast( House.fill( "devices.added" , { name: device.name } ) , "ok" );
	},

	async importFile( input ) {
		const file = input.files[ 0 ];
		input.value = "";
		if ( !file ) return;
		try {
			const reply = await Api.importPairings( await file.text() );
			const names = reply.added.concat( reply.updated );
			await this.refreshBoth();
			Dom.toast( names.length ? House.fill( "devices.import_done" , { names: names.join( ", " ) } ) : I18n.get( "devices.import_none" ) , names.length ? "ok" : "error" );
		} catch ( error ) { App.showError( error.message ); }
	},

	// A wrong PIN ends that try on the TV, so it is asked for another at once.
	async finishPair( device , protocol , pin ) {
		try {
			return await Api.deviceAdmin( device.id , "pair/finish" , { pin: pin } );
		} catch ( error ) {
			// 400: not digits, which the TV never heard of.
			if ( error.status !== 409 ) throw error;
			await Api.deviceAdmin( device.id , "pair" , { protocol: protocol } );
			Dom.get( "form-modal-field-0" ).value = "";
			throw new Error( House.fill( "devices.pin_again" , { problem: Dom.worded( error ) } ) );
		}
	},

	// The TV shows a PIN once asked, and it is typed in here. Closing the
	// dialog takes the PIN off the TV.
	async pair( device , protocol ) {
		try {
			await Api.deviceAdmin( device.id , "pair" , { protocol: protocol } );
		} catch ( error ) {
			App.showError( error.message );
			return;
		}
		const done = await Dom.form( {
			title: House.fill( "devices.pin_heading_" + protocol , { name: device.name } ),
			submit: I18n.get( "devices.pair_airplay" ),
			fields: [ { name: "pin" , label: I18n.get( "devices.pin_label" ) , required: true , maxLength: 8 , help: I18n.get( "devices.pin_help" ) } ],
			save: ( values ) => this.finishPair( device , protocol , values.pin ),
		});
		if ( !done ) {
			// Already gone if the TV gave up first: nothing to tell.
			try { await Api.deviceAdmin( device.id , "pair/cancel" ); } catch ( error ) { /* nothing was waiting */ }
			return;
		}
		await this.refresh();
		Dom.toast( House.fill( "devices.paired" , { name: device.name } ) , "ok" );
	},
};
