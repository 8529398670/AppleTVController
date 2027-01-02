// The Headphones card of the Devices screen: connecting a pair to a TV, and
// what happens by itself. Devices.init() starts it, and the devices topic
// refreshes it. app/devices/headphones.py has the rules.
const Headphones = {
	rows: [],
	FIELDS: [ "enabled" , "device_id" , "on_power" , "on_play" , "bring_back" , "automations" , "limit" ],

	async init() {
		Dom.onPress( Dom.get( "headphones-add" ) , () => this.add() );
		await this.refresh();
	},

	async refresh() {
		this.rows = ( await Api.houseList( "headphones" ) ).headphones;
		House.fillTable( "headphones-table" , this.rows.map( ( each ) => this.row( each ) ) );
	},

	tvs() {
		return House.devices.filter( ( device ) => device.kind === "apple_tv" );
	},

	// What happens by itself, in words.
	said( pair ) {
		if ( !pair.enabled ) return I18n.get( "headphones.said_never" );
		const does = [ "on_power" , "on_play" , "bring_back" ].filter( ( each ) => pair[ each ] ).map( ( each ) => I18n.get( "headphones.said_" + each ) );
		if ( !does.length ) return I18n.get( "headphones.said_by_hand" );
		return House.deviceName( pair.device_id ) + ": " + does.join( ", " );
	},

	row( pair ) {
		const small = ( text ) => Dom.el( "div" , { class: "small text-body-secondary" , text: text } );
		const buttons = pair.connected_to
			? [ House.button( I18n.get( "headphones.disconnect" ) , "secondary" , () => this.act( pair , "disconnect" , {} , "headphones.disconnected" ) ) ]
			: [ House.button( I18n.get( "headphones.connect" ) , "primary" , ( event ) => this.connect( pair , event.currentTarget ) ) ];
		return Dom.el( "tr" , { attrs: { "data-key": "headphones-" + pair.id } , children: [
			Dom.el( "td" , { children: [ Dom.el( "div" , { text: pair.name } ) , small( pair.address ) ] } ),
			Dom.el( "td" , { children: [ pair.connected_to ? Dom.badge( House.deviceName( pair.connected_to ) , "success" ) : Dom.badge( I18n.get( "headphones.not_here" ) , "secondary" ) ] } ),
			Dom.el( "td" , { children: [ Dom.el( "div" , { text: this.said( pair ) } ),
				pair.automations ? null : small( I18n.get( "headphones.said_no_automations" ) ),
				pair.held_until ? Dom.el( "div" , { class: "small text-warning-emphasis" , text: House.fill( "headphones.said_held" , { time: House.clock( pair.held_until ) } ) } ) : null,
			].filter( Boolean ) } ),
			Dom.el( "td" , { children: [ Dom.rowActions( pair.name , [ ...buttons,
				House.button( I18n.get( "headphones.settings" ) , "secondary" , () => this.edit( pair ) ),
				House.button( I18n.get( "devices.forget" ) , "danger" , () => House.remove( "headphones" , pair , "undo.deleted_headphones" , () => this.refresh() ) ),
			] ) ] } ),
		]});
	},

	async act( pair , what , body , said ) {
		try {
			const now = await Api.houseDo( "headphones" , pair.id , what , body );
			Dom.toast( House.fill( said , { name: pair.name , device: House.deviceName( now.connected_to || pair.connected_to ) } ) , "ok" );
		} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
		await this.refresh();
	},

	// To the TV they belong to, the only one there is, or whichever is picked.
	async connect( pair , button ) {
		const tvs = this.tvs();
		let on = pair.device_id || ( tvs.length === 1 ? tvs[ 0 ].id : "" );
		if ( !on ) {
			on = await Dom.form( {
				title: House.fill( "headphones.connect_heading" , { name: pair.name } ),
				submit: I18n.get( "headphones.connect" ),
				fields: [ { name: "device_id" , label: I18n.get( "headphones.connect_label" ) , type: "select" , value: Remote.chosen , options: tvs.map( ( device ) => ( { value: device.id , label: device.name } ) ) } ],
				save: async ( values ) => values.device_id,
			});
			if ( !on ) return;
		}
		await Dom.busy( button , () => this.act( pair , "connect" , { device_id: on } , "headphones.connected" ) );
	},

	edit( pair ) {
		const check = ( name ) => ( { name: name , label: I18n.get( "headphones." + name ) , type: "checkbox" , value: pair[ name ] , help: I18n.get( "headphones." + name + "_help" ) } );
		return Dom.form( {
			title: pair.name,
			fields: [
				check( "enabled" ),
				{ name: "device_id" , label: I18n.get( "headphones.device_id" ) , type: "select" , value: pair.device_id , help: I18n.get( "headphones.device_id_help" ),
					options: [ { value: "" , label: I18n.get( "headphones.device_none" ) } ].concat( this.tvs().map( ( device ) => ( { value: device.id , label: device.name } ) ) ) },
				check( "on_power" ) , check( "on_play" ) , check( "bring_back" ) , check( "automations" ),
				{ name: "limit" , label: I18n.get( "headphones.limit" ) , type: "number" , min: 1 , max: 10 , value: pair.limit , required: true , help: I18n.get( "headphones.limit_help" ) },
			],
			save: ( values ) => House.save( "headphones" , Object.fromEntries( [ ...this.FIELDS , "id" , "version" ].map( ( each ) => [ each , pair[ each ] ] ) ) , values , "undo.edit_headphones" , () => this.refresh() ),
		});
	},

	async add() {
		const added = await Dom.form( {
			title: I18n.get( "headphones.add" ),
			submit: I18n.get( "devices.add" ),
			fields: [
				{ name: "name" , label: I18n.get( "devices.name_label" ) , required: true , maxLength: 60 },
				{ name: "address" , label: I18n.get( "headphones.address_label" ) , required: true , placeholder: "34:0E:22:00:00:01" , help: I18n.get( "headphones.address_help" ) },
			],
			save: ( values ) => Api.houseSave( "headphones" , "" , values ),
		});
		if ( added ) await this.refresh();
	},
};
