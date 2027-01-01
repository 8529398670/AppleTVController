// The Scenes screen: one card each, and the button on it runs it.
const Scenes = {
	ICONS: [ "film" , "tv" , "moon-stars" , "sun" , "music-note-beamed" , "controller" , "cup-hot" , "headphones" , "volume-mute" , "power" , "house" , "stars" ],

	async init() {
		Dom.onPress( Dom.get( "scenes-new" ) , () => this.edit( null ) );
		Changes.watch( "scenes" , { screen: "scenes" , refresh: () => this.refresh() } );
		this.paint();
	},

	async refresh() {
		House.scenes = ( await Api.houseList( "scenes" ) ).scenes;
		this.paint();
		Remote.paintScenes();
	},

	paint() {
		Dom.show( Dom.get( "scenes-empty" ) , House.scenes.length === 0 );
		Dom.swap( Dom.get( "scenes-grid" ) , ...House.scenes.map( ( scene ) => this.card( scene ) ) );
	},

	card( scene ) {
		const edit = House.button( I18n.get( "house.edit" ) , "secondary" , () => this.edit( scene ) );
		const remove = House.button( I18n.get( "house.delete" ) , "danger" , () => House.remove( "scenes" , scene , "undo.deleted_scene" , () => this.refresh() ) );
		const failed = scene.last_result && scene.last_result !== "ok"
			? Dom.el( "p" , { class: "small text-danger-emphasis mb-0" , text: House.fill( "scenes.last" , { result: scene.last_result } ) } ) : null;
		const actions = Dom.rowActions( scene.name , [ edit , remove ] );
		actions.setAttribute( "data-write" , "" );
		const run = this.runButton( scene , "btn btn-primary w-100" );
		return Dom.el( "div" , { class: "col" , attrs: { "data-key": "scene-" + scene.id } , children: [
			Dom.el( "section" , { class: "card h-100" , children: [
				Dom.el( "div" , { class: "card-body vstack gap-2" , children: [
					run,
					Dom.el( "p" , { class: "small text-body-secondary mb-0 flex-grow-1" , text: House.saySteps( scene.steps ) } ),
					failed,
					actions,
				].filter( Boolean ) } ),
			]}),
		]});
	},

	// Also the Remote's. A scene with no device of its own runs on the one
	// chosen there.
	runButton( scene , look ) {
		const button = Dom.el( "button" , { class: look , attrs: { type: "button" , "data-write": "" , "data-key": look + scene.id },
			children: [ House.icon( scene.icon ) , Dom.el( "span" , { class: "ms-2" , text: scene.name } ) ],
			on: { click: () => this.run( scene ) } } );
		return button;
	},

	async run( scene ) {
		try {
			House.tellRun( await Api.houseDo( "scenes" , scene.id , "run" , { device_id: scene.device_id ? "" : Remote.chosen || "" } ) );
		} catch ( error ) {
			Dom.toast( Dom.worded( error ) , "error" );
		}
	},

	edit( scene ) {
		const now = scene || { name: "" , icon: "film" , device_id: "" , steps: [] };
		return Dom.form( {
			wide: true,
			title: scene ? House.fill( "scenes.edit_heading" , { name: scene.name } ) : I18n.get( "scenes.new_heading" ),
			fields: [
				{ name: "name" , label: I18n.get( "house.name_label" ) , value: now.name , required: true , maxLength: 60 },
				{ name: "icon" , label: I18n.get( "scenes.icon_label" ) , type: "select" , value: now.icon,
					options: this.ICONS.map( ( icon ) => ( { value: icon , label: I18n.get( "scenes.icon_" + icon ) } ) ) },
				{ name: "device_id" , label: I18n.get( "scenes.device_label" ) , type: "select" , value: now.device_id,
					options: House.deviceOptions( I18n.get( "scenes.device_any" ) ) , help: I18n.get( "scenes.device_help" ) },
				House.stepsField( { value: now.steps , scenes: false , device: I18n.get( "scenes.step_device" ) } ),
			],
			save: ( values ) => House.save( "scenes" , scene , values , "undo.edit_scene" , () => this.refresh() ),
		});
	},
};
