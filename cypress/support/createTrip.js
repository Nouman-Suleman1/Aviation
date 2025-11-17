Cypress.Commands.add("createTrip", () => {

  cy.get("#trip-index > header > div > a")
    .click();

  cy.fixture("trip").then((tripInfo) => {
    cy.get("#id_title")
      .type(tripInfo.name, { delay: 30 });

    cy.get("#id_description")
      .type(tripInfo.description, { delay: 30 });

    cy.get('input.pilot-autocomplete').clear()
      .type(tripInfo.pilot, { delay: 30 }).first().click();

    cy.wait(1000);

    cy.get("ul.ui-autocomplete li")
      .first().click({ force: true });

    cy.get('input.passenger-autocomplete').clear()
      .type(tripInfo.passenger, { delay: 30 });

    cy.wait(1000);

    cy.get("ul.ui-autocomplete li")
      .first().click({ force: true });

    cy.get(".end_location").type(tripInfo.endLocation, {
      delay: 30,
      force: true
    });

    cy.wait(2000);

    cy.get("ul.ui-autocomplete li")
      .first().click({ force: true });

    cy.get('select.asset_used')
      .find('option')
      .contains('Aircraft')
      .next()
      .invoke('val')
      .then((nextOptionValue) => {
        cy.get('select.asset_used').select(nextOptionValue);
      });

    cy.get("select.invoicee")
      .first().select(tripInfo.leasedBy);

    cy.get("input.start_date")
      .type(Cypress.moment().format("YYYY-MM-DD"), { delay: 30 });

    cy.get("input.end_date")
      .type(Cypress.moment().add(1, "day").format("YYYY-MM-DD"), { delay: 30 });

    cy.get("input.engine_hours")
      .type(tripInfo.hours, { delay: 30 });

    cy.get(".start_location").type(tripInfo.startLocation, {
      delay: 30,
      force: true
    });
    cy.wait(2000);

    cy.get("ul.ui-autocomplete li")
      .first().click({ force: true });

    cy.get("input.fuel_burned")
      .type(tripInfo.galons, { delay: 30 });

    cy.get("input.distance")
      .type(tripInfo.nauticalMiles, { delay: 30 });
  })

  cy.get("#save-trip-button-bottom")
    .click();
})