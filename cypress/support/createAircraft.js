import faker from 'faker';
Cypress.Commands.add("createAircraft", (attach_file = false) => {

  cy.get("#aircraft-index > header > nav > a").click();
  fillAircraftForm();

  if (attach_file) {
    attachFile();
  }

  cy.get("#aircraft-new > form > header > nav > button").click({
    force: true,
    log: true,
    timeout: 3000,
  });
})

const attachFile = () => {
  /// click ATTACHMENTS button
  cy.get("#attachments > a.button-add").click();

  /// select an attachment
  cy.fixture("testPicture.png").then((fileContent) => {
    cy.get("#id_attachments").attachFile({
      fileContent: fileContent.toString(),
      fileName: "testPicture.png",
      mimeType: "image/png",
    });
  });
};
const fillAircraftForm = () => {
  let random_tail_number = faker.random.alphaNumeric(15);
  let random_make = faker.random.alphaNumeric(15);
  let random_model = faker.random.alphaNumeric(15);
  cy.get('#id_tail_number')
    .type(random_tail_number, { delay: 30 });

  cy.get('#id_make')
    .type(random_make, { delay: 30 });

  cy.get('#id_model')
    .type(random_model, { delay: 30 });

  cy.fixture("aircraft").then((aircraftInfo) => {
    cy.get('#id_serial_number')
      .type(aircraftInfo.serial_number, { delay: 30 });

    cy.get('#id_owner_chosen > a')
      .click();

    cy.get('#id_owner_chosen > div.chosen-drop > ul > li')
      .eq(1).click();

    cy.get('#id_rate')
      .type(aircraftInfo.rate, { delay: 30 });

    cy.get('#id_engine_hours')
      .type(aircraftInfo.engine_hours, { delay: 30 });

    cy.get('#id_carrying_capacity')
      .type(aircraftInfo.carrying_capacity, { delay: 30 });

    cy.get('#id_fuel_capacity')
      .type(aircraftInfo.fuel_capacity, { delay: 30 });

    cy.get('#id_date_purchased')
      .type(aircraftInfo.date_purchased, { delay: 30 });

    cy.get('[data-target=id_purchase_price]')
      .type(aircraftInfo.purchase_price, { delay: 30 });

    cy.get('#id_date_sold')
      .type(aircraftInfo.date_sold, { delay: 30 });

    cy.get('[data-target=id_sale_price]')
      .type(aircraftInfo.sale_price, { delay: 30 });

    });
};
