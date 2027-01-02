// The Automations screen: when this happens, do these steps. Everyone
// makes and changes them; a viewer only sees them.
const Automations = {
	TRIGGERS: [ "headphones_connected" , "headphones_disconnected" , "playing_started" , "playing_paused" , "playing_stopped" , "app_opened" , "app_in_front" , "power_on" , "power_off" ],
	rows: [],

	async init() {
		Dom.show( Dom.get( "automations-tools" ) , House.canEdit() );
		Dom.show( Dom.get( "automations-actions" ) , House.canEdit() );
		Dom.onPress( Dom.get( "automations-new" ) , () => this.edit( null ) );
		Changes.watch( "automations" , { screen: "automations" , refresh: () => this.refresh() } );
		await this.refresh();
	},

	async refresh() {
		this.rows = ( await Api.houseList( "automations" ) ).automations;
		House.fillTable( "automations-table" , this.rows.map( ( each ) => this.row( each ) ) );
	},

	// "AirPods connect", and under it what narrows that down.
	when( rule ) {
		const only = [
			rule.device_id ? House.deviceName( rule.device_id ) : "",
			rule.app ? House.fill( "automations.said_app" , { app: House.apps[ rule.app ] || rule.app } ) : "",
			rule.days.length ? House.daysText( rule.days ) : "",
			rule.after ? House.fill( "automations.said_time" , { after: rule.after , before: rule.before } ) : "",
		].filter( Boolean ).join( " · " );
		return Dom.el( "div" , { children: [
			Dom.el( "div" , { text: I18n.get( "automations." + rule.trigger ) } ),
			only ? Dom.el( "div" , { class: "small text-body-secondary" , text: only } ) : null,
		].filter( Boolean ) } );
	},

	row( rule ) {
		const cells = [
			Dom.el( "td" , { children: [ Dom.el( "div" , { text: rule.name } ),
				Dom.badge( I18n.get( rule.enabled ? "house.switched_on" : "house.switched_off" ) , rule.enabled ? "success" : "secondary" ) ] } ),
			Dom.el( "td" , { children: [ this.when( rule ) ] } ),
			Dom.el( "td" , { text: House.saySteps( rule.steps ) } ),
			Dom.el( "td" , { children: [ House.lastRun( rule ) ] } ),
		];
		if ( House.canEdit() ) cells.push( Dom.el( "td" , { children: [ Dom.rowActions( rule.name , [
			House.button( I18n.get( "house.edit" ) , "secondary" , () => this.edit( rule ) ),
			House.button( I18n.get( rule.enabled ? "house.turn_off" : "house.turn_on" ) , "secondary" , () => this.toggle( rule ) ),
			House.button( I18n.get( "automations.try" ) , "secondary" , () => this.try( rule ) ),
			House.button( I18n.get( "house.delete" ) , "danger" , () => House.remove( "automations" , rule , "undo.deleted_automation" , () => this.refresh() ) ),
		])]}));
		return Dom.el( "tr" , { attrs: { "data-key": "automation-" + rule.id } , children: cells } );
	},

	// What the server takes, from what it answered.
	fields( rule ) {
		const { name , trigger , device_id , app , after , before , days , zone , cooldown_seconds , steps , enabled } = rule;
		return { name , trigger , device_id , app , after , before , days , zone , cooldown_seconds , steps , enabled };
	},

	async toggle( rule ) {
		try {
			await House.save( "automations" , rule , { ...this.fields( rule ) , enabled: !rule.enabled } , "undo.switch_automation" , () => this.refresh() );
		} catch ( error ) { App.showError( error.message ); }
	},

	// Needs a device to act on when the automation is for any of them.
	async try( rule ) {
		let on = rule.device_id;
		if ( !on ) {
			on = await Dom.form( {
				title: House.fill( "automations.try_heading" , { name: rule.name } ),
				submit: I18n.get( "automations.try" ),
				fields: [ { name: "device_id" , label: I18n.get( "automations.try_device" ) , type: "select" , value: Remote.chosen,
					options: House.devices.map( ( device ) => ( { value: device.id , label: device.name } ) ) } ],
				save: async ( values ) => values.device_id,
			});
			if ( !on ) return;
		}
		try {
			House.tellRun( await Api.houseDo( "automations" , rule.id , "run" , { device_id: on } ) );
		} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
	},

	edit( rule ) {
		const now = rule || { name: "" , trigger: "headphones_connected" , device_id: "" , app: "" , after: "" , before: "" , days: [] , zone: House.zone() , cooldown_seconds: 10 , steps: [ { type: "volume" , level: 30 } ] , enabled: true };
		return Dom.form( {
			wide: true,
			title: rule ? House.fill( "automations.edit_heading" , { name: rule.name } ) : I18n.get( "automations.new_heading" ),
			fields: [
				{ name: "name" , label: I18n.get( "house.name_label" ) , value: now.name , required: true , maxLength: 60 },
				{ name: "trigger" , label: I18n.get( "automations.trigger_label" ) , type: "select" , value: now.trigger,
					options: this.TRIGGERS.map( ( each ) => ( { value: each , label: I18n.get( "automations." + each ) } ) ) },
				{ name: "device_id" , label: I18n.get( "automations.device_label" ) , type: "select" , value: now.device_id , options: House.deviceOptions( I18n.get( "automations.device_any" ) ) },
				House.stepsField( { value: now.steps , scenes: true , device: I18n.get( "automations.step_device" ) } ),
				{ name: "app" , label: I18n.get( "automations.app_label" ) , type: "select" , value: now.app , options: this.appOptions( now.app ) },
				{ name: "days" , label: I18n.get( "house.days_label" ) , type: "checks" , value: now.days , options: House.dayOptions() , help: I18n.get( "automations.days_help" ) },
				{ name: "after" , label: I18n.get( "automations.after_label" ) , type: "time" , value: now.after },
				{ name: "before" , label: I18n.get( "automations.before_label" ) , type: "time" , value: now.before },
				{ name: "zone" , label: I18n.get( "house.zone_label" ) , value: now.zone , required: true },
				{ name: "cooldown_seconds" , label: I18n.get( "automations.cooldown_label" ) , type: "number" , min: 0 , max: 86400 , value: now.cooldown_seconds , required: true },
				{ name: "enabled" , label: I18n.get( "house.enabled_label" ) , type: "checkbox" , value: now.enabled },
			],
			save: ( values ) => House.save( "automations" , rule , values , "undo.edit_automation" , () => this.refresh() ),
		});
	},

	// Every app known, and the one it already has even if that is not.
	appOptions( current ) {
		const all = Object.entries( House.apps ).map( ( [ id , name ] ) => ( { value: id , label: name } ) );
		if ( current && !House.apps[ current ] ) all.push( { value: current , label: current } );
		return [ { value: "" , label: I18n.get( "automations.app_any" ) } ].concat( all.sort( ( one , other ) => one.label.localeCompare( other.label ) ) );
	},
};
