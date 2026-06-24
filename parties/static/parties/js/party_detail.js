document.addEventListener("DOMContentLoaded", () => {

    const amountField =
        document.querySelector("#id_amount");

    if(amountField){

        amountField.addEventListener("focus", () => {
            amountField.select();
        });

    }

});