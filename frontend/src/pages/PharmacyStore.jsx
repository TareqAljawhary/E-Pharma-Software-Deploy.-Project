import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getPharmacy, listProducts } from "../api";
import { ErrorBox } from "../components/ui";
import ProductCard from "../components/ProductCard";
import PharmacyMap from "../components/PharmacyMap";
import { ShieldIcon } from "../components/Icons";
import useCategories from "../useCategories";
import { distanceKm, km, useMyLocation } from "../geo";
import { t } from "../i18n";

// One pharmacy's own store: where it is and everything it sells.
export default function PharmacyStore() {
  const { id } = useParams();
  const [pharmacy, setPharmacy] = useState(null);
  const [products, setProducts] = useState(null);
  const [error, setError] = useState(null);
  const { nameOf } = useCategories();
  const { location } = useMyLocation();

  useEffect(() => {
    setPharmacy(null); setProducts(null); setError(null);
    getPharmacy(id).then(setPharmacy).catch(setError);
    listProducts({ pharmacy_id: id, limit: 100 }).then(setProducts).catch(() => setProducts([]));
  }, [id]);

  if (error) return <><ErrorBox error={error} /><Link to="/pharmacies">{t("All pharmacies")}</Link></>;
  if (!pharmacy) return <p className="muted">{t("Loading…")}</p>;
  const d = distanceKm(location, { lat: pharmacy.latitude, lng: pharmacy.longitude });
  const phone = pharmacy.phone.replace(/^0(\d{3})(\d{3})(\d{2})(\d{2})$/, "0$1 $2 $3 $4");

  return (
    <>
      <nav className="breadcrumb" aria-label={t("Breadcrumb")}>
        <Link to="/">{t("Home")}</Link><span>/</span><Link to="/pharmacies">{t("Pharmacies")}</Link><span>/</span>
        <span aria-current="page">{pharmacy.name}</span>
      </nav>
      <section className="store-head card">
        <div className="store-info">
          <h1>{pharmacy.name}</h1>
          <p className="verified"><ShieldIcon size={16} /> {t("Verified pharmacy")}</p>
          <dl className="store-facts">
            <div><dt>{t("Address")}</dt><dd>{pharmacy.address}, {pharmacy.district} / {pharmacy.city}</dd></div>
            {pharmacy.owner_name && <div><dt>{t("Pharmacist")}</dt><dd>{pharmacy.owner_name}</dd></div>}
            <div><dt>{t("Phone")}</dt><dd><a href={`tel:${pharmacy.phone}`}>{phone}</a></dd></div>
            {d != null && <div><dt>{t("Distance")}</dt><dd>{t("{d} from you", { d: km(d) })}</dd></div>}
          </dl>
        </div>
        <PharmacyMap pharmacies={[pharmacy]} selectedId={pharmacy.id} me={location} height={240} label={t("Where {name} is", { name: pharmacy.name })} />
      </section>

      <section className="block">
        <h2 className="section-title">{t("Products from this pharmacy")}</h2>
        {products === null ? (
          <div className="grid">{[0, 1, 2, 3].map((i) => <div key={i} className="product-card skeleton" />)}</div>
        ) : products.length === 0 ? <div className="empty"><p>{t("This pharmacy has no products yet.")}</p></div> : (
          <div className="grid">
            {products.map((p) => <ProductCard key={p.id} product={p} categoryName={nameOf(p.category_id)} fromStore />)}
          </div>
        )}
      </section>
    </>
  );
}
